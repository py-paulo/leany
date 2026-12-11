import unittest
from datetime import datetime, timezone

from models import text_hash
from modules.storage import MongoQuoteStorage
from tests.test_sqlite_storage import Clock, quote


class FakeQuotes:
    def __init__(self):
        self.docs = {}
        self.unique_index = None

    def create_index(self, key, unique=False):
        self.unique_index = (key, unique)

    def find_one(self, query):
        return self.docs.get(query["_id"])

    def replace_one(self, query, document, upsert=False):
        self.docs[query["_id"]] = dict(document)


class MongoQuoteStorageTest(unittest.TestCase):
    def test_uses_text_hash_as_id_and_keeps_the_first_collection_date(self):
        collection = FakeQuotes()
        clock = Clock([
            datetime(2026, 12, 11, 12, 0, tzinfo=timezone.utc),
            datetime(2026, 12, 11, 13, 0, tzinfo=timezone.utc),
        ])
        storage = MongoQuoteStorage(
            "mongodb://localhost:27017",
            "quotes",
            clock=clock,
            collection=collection,
        )

        storage.save([quote()])
        storage.save([quote(author="Another", next_url="/page/3/")])

        self.assertEqual(collection.unique_index, ("id", True))
        self.assertEqual(list(collection.docs), [text_hash("A quote")])
        document = collection.docs[text_hash("A quote")]
        self.assertEqual(document["_id"], text_hash("A quote"))
        self.assertEqual(document["id"], text_hash("A quote"))
        self.assertNotIn("next_url", document)
        self.assertEqual(document["author"]["name"], "Another")
        self.assertEqual(document["collected_at"], "2026-12-11T12:00:00+00:00")
        self.assertEqual(document["updated_at"], "2026-12-11T13:00:00+00:00")

    def test_stores_last_execution_and_clears_the_page_url(self):
        execution = FakeQuotes()
        clock = Clock([
            datetime(2026, 12, 11, 12, 0, tzinfo=timezone.utc),
            datetime(2026, 12, 11, 13, 0, tzinfo=timezone.utc),
        ])
        storage = MongoQuoteStorage(
            "mongodb://localhost:27017",
            "quotes",
            clock=clock,
            collection=FakeQuotes(),
            execution=execution,
        )

        self.assertIsNone(storage.execution())
        storage.save_execution("https://quotes.toscrape.com/page/2/")
        storage.save_execution(None)
        state = storage.execution()

        self.assertEqual(state["executed_at"], "2026-12-11T13:00:00+00:00")
        self.assertIsNone(state["last_page_url"])
        self.assertEqual(execution.docs["current"]["_id"], "current")


if __name__ == "__main__":
    unittest.main()
