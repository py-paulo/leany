import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from index import create_app
from jobs.scraping_job import LocalScrapingJob
from models.quote_repository import MongoQuoteRepository, SqliteQuoteRepository, merge_execution
from websockets.exceptions import ConnectionClosedError
from websocket_server import handle_status_message, serve_job_connection


def document(text="A quote", author="Author", tag="life"):
    return {
        "id": "a" * 32,
        "text": text,
        "author": {"name": author, "url": "https://quotes.toscrape.com/author/Author"},
        "tags": [{"name": tag, "url": f"https://quotes.toscrape.com/tag/{tag}/page/1/"}],
        "collected_at": "2026-12-11T12:00:00+00:00",
        "updated_at": "2026-12-11T12:00:00+00:00",
    }


class FakeQuotes:
    def __init__(self, documents):
        self.documents = documents

    def find(self):
        return [dict(item, _id=item["id"]) for item in self.documents]

    def find_one(self, query):
        for item in self.documents:
            if item["id"] == query["_id"]:
                return dict(item, _id=item["id"])
        return None


class ApiTest(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.path = Path(self.directory.name) / "quotes.db"
        connection = sqlite3.connect(self.path)
        connection.execute("CREATE TABLE quotes (id TEXT PRIMARY KEY, document TEXT NOT NULL)")
        first = document()
        second = document(text="Another quote", author="Other", tag="books")
        second["id"] = "b" * 32
        second["collected_at"] = "2026-12-11T13:00:00+00:00"
        for item in (first, second):
            connection.execute(
                "INSERT INTO quotes (id, document) VALUES (?, ?)",
                (item["id"], json.dumps(item)),
            )
        connection.commit()
        connection.close()
        self.client = create_app(SqliteQuoteRepository(str(self.path)), storage="sqlite").test_client()

    def tearDown(self):
        self.directory.cleanup()

    def test_swagger_documents_the_api(self):
        spec = self.client.get("/openapi.json")
        page = self.client.get("/docs")
        paths = spec.get_json()["paths"]

        self.assertEqual(spec.status_code, 200)
        self.assertIn("/quotes", paths)
        self.assertIn("/quotes/{quote_hash}", paths)
        self.assertIn("/scraping", paths)
        self.assertIn("/scraping/{execution_id}", paths)
        self.assertIn("/health", paths)
        self.assertEqual(page.status_code, 200)
        self.assertIn(b"swagger-ui", page.data)
        self.assertEqual(self.client.get("/static/swagger/swagger-ui-bundle.js").status_code, 200)
        self.assertEqual(self.client.get("/static/swagger/swagger-ui.css").status_code, 200)

    def test_health(self):
        response = self.client.get("/health", headers={"Accept": "application/json"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["status"], "ok")
        self.assertEqual(response.get_json()["storage"], "sqlite")

    def test_health_exposes_prometheus_metrics(self):
        repository = SqliteQuoteRepository(str(self.path))
        repository.create_execution({
            "id": "exec1",
            "status": "completed",
            "started_at": "2026-12-11T12:00:00+00:00",
            "finished_at": "2026-12-11T12:00:10+00:00",
            "pages_processed": 2,
            "records_found": 20,
            "records_stored": 20,
            "errors": ["timeout"],
            "strategy": "local",
        })

        response = self.client.get("/quotes")
        metrics = self.client.get("/health")
        body = metrics.get_data(as_text=True)

        self.assertEqual(metrics.status_code, 200)
        self.assertIn("text/plain", metrics.content_type)
        self.assertIn('application_up{storage="sqlite"} 1.0', body)
        self.assertIn('scraping_executions{status="completed"} 1.0', body)
        self.assertIn("scraping_pages_processed 2.0", body)
        self.assertIn("scraping_records_found 20.0", body)
        self.assertIn("scraping_records_stored 20.0", body)
        self.assertIn("scraping_errors 1.0", body)
        self.assertIn("scraping_duration_seconds_sum 10.0", body)
        self.assertIn("scraping_duration_seconds_count 1.0", body)
        self.assertIn("quotes_stored 2.0", body)
        self.assertIn('http_requests_total{method="GET",path="/quotes",status="200"}', body)
        self.assertIn("process_resident_memory_bytes", body)
        self.assertIn("process_cpu_seconds_total", body)
        self.assertEqual(response.status_code, 200)

    def test_lists_quotes_filtered_by_author_and_tag(self):
        response = self.client.get("/quotes?author=Other&tag=books&sort=text&order=asc")
        self.assertEqual(response.status_code, 200)
        body = response.get_json()
        self.assertEqual(body["total"], 1)
        self.assertEqual(body["data"][0]["text"], "Another quote")

    def test_rejects_invalid_page(self):
        response = self.client.get("/quotes?page=0")
        self.assertEqual(response.status_code, 400)

    def test_limits_each_page_to_five_quotes(self):
        connection = sqlite3.connect(self.path)
        for index in range(4):
            item = document(text=f"Quote {index}", author=f"Author {index}")
            item["id"] = f"{index}" * 32
            connection.execute(
                "INSERT INTO quotes (id, document) VALUES (?, ?)",
                (item["id"], json.dumps(item)),
            )
        connection.commit()
        connection.close()

        first_page = self.client.get("/quotes").get_json()
        second_page = self.client.get("/quotes?page=2").get_json()
        rejected = self.client.get("/quotes?per_page=6")

        self.assertEqual(first_page["per_page"], 5)
        self.assertEqual(len(first_page["data"]), 5)
        self.assertEqual(first_page["total"], 6)
        self.assertEqual(len(second_page["data"]), 1)
        self.assertEqual(rejected.status_code, 400)

    def test_gets_quote_by_hash(self):
        response = self.client.get(f"/quotes/{'a' * 32}")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["author"]["name"], "Author")

    def test_missing_hash_returns_not_found(self):
        response = self.client.get(f"/quotes/{'c' * 32}")
        self.assertEqual(response.status_code, 404)

    def test_invalid_hash_returns_bad_request(self):
        response = self.client.get("/quotes/not-a-hash")
        self.assertEqual(response.status_code, 400)


class MemoryExecutions:
    def __init__(self):
        self.items = {}

    def create_execution(self, document):
        self.items[document["id"]] = dict(document)
        return document

    def get_execution(self, execution_id):
        item = self.items.get(execution_id)
        return dict(item) if item else None

    def update_execution(self, execution_id, fields):
        current = self.get_execution(execution_id)
        if current is None:
            return None
        updated = merge_execution(current, fields)
        self.items[execution_id] = updated
        return updated


class FakeJob:
    def __init__(self, failure=None):
        self.started = []
        self.failure = failure

    def start(self, execution_id):
        if self.failure:
            raise self.failure
        self.started.append(execution_id)


class ScrapingRouteTest(unittest.TestCase):
    def test_post_stores_execution_and_get_returns_live_status(self):
        repository = MemoryExecutions()
        job = FakeJob()
        client = create_app(repository, storage="sqlite", job=job).test_client()

        created = client.post("/scraping")
        execution_id = created.get_json()["id"]

        self.assertEqual(created.status_code, 201)
        self.assertEqual(job.started, [execution_id])
        self.assertEqual(client.get(f"/scraping/{execution_id}").get_json()["status"], "pending")

        handle_status_message(repository, json.dumps({
            "execution_id": execution_id,
            "status": "running",
            "pages_processed": 2,
            "records_found": 20,
            "records_stored": 15,
            "error": None,
        }))
        body = client.get(f"/scraping/{execution_id}").get_json()
        self.assertEqual(body["status"], "running")
        self.assertEqual(body["pages_processed"], 2)
        self.assertEqual(body["records_stored"], 15)
        self.assertIsNotNone(body["started_at"])

    def test_post_marks_execution_failed_when_the_job_cannot_start(self):
        repository = MemoryExecutions()
        client = create_app(repository, job=FakeJob(failure=FileNotFoundError("python ausente"))).test_client()
        response = client.post("/scraping")
        self.assertEqual(response.status_code, 400)
        execution_id = next(iter(repository.items))
        self.assertEqual(repository.get_execution(execution_id)["status"], "failed")


class ClosingConnection:
    def __iter__(self):
        yield json.dumps({"execution_id": "abc", "status": "completed"})
        raise ConnectionClosedError(None, None)


class WebsocketCloseTest(unittest.TestCase):
    def test_closed_job_connection_is_reported_without_raising(self):
        repository = MemoryExecutions()
        repository.create_execution({
            "id": "abc",
            "status": "running",
            "started_at": "2026-12-11T12:00:00+00:00",
            "finished_at": None,
            "pages_processed": 1,
            "records_found": 1,
            "records_stored": 1,
            "errors": [],
            "strategy": "local",
        })

        serve_job_connection(repository, ClosingConnection())

        self.assertEqual(repository.get_execution("abc")["status"], "completed")


class LocalJobTest(unittest.TestCase):
    def test_starts_job_with_the_configured_python_and_project_root(self):
        calls = {}

        def popen(command, cwd, env):
            calls["command"] = command
            calls["cwd"] = cwd
            calls["env"] = env

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            python_path = root / "python.exe"
            python_path.write_text("", encoding="utf-8")
            job = LocalScrapingJob(str(python_path), str(root), "ws://127.0.0.1:8765", popen=popen)
            job.start("abc")

        self.assertEqual(calls["command"], [str(python_path), "job.py"])
        self.assertEqual(calls["cwd"], str(root))
        self.assertEqual(calls["env"]["EXECUTION_ID"], "abc")
        self.assertEqual(calls["env"]["WEBSOCKET_URL"], "ws://127.0.0.1:8765")


class MongoRepositoryTest(unittest.TestCase):
    def test_reads_quote_without_mongo_id(self):
        repository = MongoQuoteRepository("mongodb://localhost", "quotes", collection=FakeQuotes([document()]))
        found = repository.find("a" * 32)
        self.assertNotIn("_id", found)
        self.assertEqual(found["text"], "A quote")


if __name__ == "__main__":
    unittest.main()
