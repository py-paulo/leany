import json
import sqlite3
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from models import text_hash
from modules.storage import SqliteQuoteStorage


class Clock:
    def __init__(self, moments):
        self.moments = list(moments)

    def __call__(self):
        return self.moments.pop(0)


def quote(text="A quote", author="Author", next_url="/page/2/", tags=None):
    return {
        "text": text,
        "author": {"name": author, "url": "https://quotes.toscrape.com/author/Author"},
        "tags": tags or [{"name": "life", "url": "https://quotes.toscrape.com/tag/life/page/1/"}],
        "next_url": next_url,
    }


class SqliteQuoteStorageTest(unittest.TestCase):
    def test_saves_quote_document_without_next_url_and_updates_in_place(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "quotes.db"
            clock = Clock([
                datetime(2026, 12, 11, 12, 0, tzinfo=timezone.utc),
            ])
            storage = SqliteQuoteStorage(str(path), clock=clock)

            storage.save([quote()])
            storage.save([quote(next_url="/page/3/")])

            connection = sqlite3.connect(path)
            rows = connection.execute("SELECT id, document FROM quotes").fetchall()
            connection.close()

        self.assertEqual(len(rows), 1)
        document = json.loads(rows[0][1])
        self.assertEqual(rows[0][0], text_hash("A quote"))
        self.assertEqual(document["id"], text_hash("A quote"))
        self.assertNotIn("next_url", document)
        self.assertEqual(document["text"], "A quote")
        self.assertEqual(document["author"]["name"], "Author")
        self.assertEqual(document["tags"][0]["name"], "life")
        self.assertEqual(document["collected_at"], "2026-12-11T12:00:00+00:00")
        self.assertEqual(document["updated_at"], "2026-12-11T12:00:00+00:00")

    def test_updates_changed_fields_and_refreshes_only_updated_at(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "quotes.db"
            clock = Clock([
                datetime(2026, 12, 11, 12, 0, tzinfo=timezone.utc),
                datetime(2026, 12, 11, 13, 0, tzinfo=timezone.utc),
            ])
            storage = SqliteQuoteStorage(str(path), clock=clock)
            changed_tags = [{"name": "books", "url": "https://quotes.toscrape.com/tag/books/page/1/"}]

            storage.save([quote()])
            storage.save([quote(tags=changed_tags)])

            connection = sqlite3.connect(path)
            document = json.loads(connection.execute("SELECT document FROM quotes").fetchone()[0])
            connection.close()

        self.assertEqual(document["tags"], changed_tags)
        self.assertEqual(document["collected_at"], "2026-12-11T12:00:00+00:00")
        self.assertEqual(document["updated_at"], "2026-12-11T13:00:00+00:00")

    def test_stores_last_execution_and_clears_the_page_url(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "quotes.db"
            clock = Clock([
                datetime(2026, 12, 11, 12, 0, tzinfo=timezone.utc),
                datetime(2026, 12, 11, 13, 0, tzinfo=timezone.utc),
            ])
            storage = SqliteQuoteStorage(str(path), clock=clock)

            self.assertIsNone(storage.execution())
            storage.save_execution("https://quotes.toscrape.com/page/2/")
            storage.save_execution(None)
            state = storage.execution()

        self.assertEqual(state["executed_at"], "2026-12-11T13:00:00+00:00")
        self.assertIsNone(state["last_page_url"])


if __name__ == "__main__":
    unittest.main()
