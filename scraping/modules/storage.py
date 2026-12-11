import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

from logger import logger
from models import Execution, Quote, text_hash
from modules.abstract.storage import QuoteStorage


class SqliteQuoteStorage(QuoteStorage):

    def __init__(self, path: str, clock=None):
        self.path = path
        self._clock = clock or (lambda: datetime.now(timezone.utc))
        if path != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        with self._session() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS quotes (
                    id TEXT PRIMARY KEY,
                    document TEXT NOT NULL
                )
                """
            )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS execution (
                    id INTEGER PRIMARY KEY CHECK (id = 1),
                    executed_at TEXT NOT NULL,
                    last_page_url TEXT
                )
                """
            )

    def save(self, quotes: list[dict]) -> int:
        if not quotes:
            return 0
        stored = 0
        with self._session() as connection:
            for raw in quotes:
                if self._upsert(connection, raw):
                    stored += 1
        logger.info("Stored {} quotes", stored)
        return stored

    def execution(self) -> dict | None:
        with self._session() as connection:
            row = connection.execute(
                "SELECT executed_at, last_page_url FROM execution WHERE id = 1"
            ).fetchone()
        if not row:
            return None
        return Execution(executed_at=row[0], last_page_url=row[1]).document()

    def save_execution(self, last_page_url: str | None) -> None:
        state = Execution(executed_at=self._clock().isoformat(), last_page_url=last_page_url)
        with self._session() as connection:
            connection.execute(
                """
                INSERT INTO execution (id, executed_at, last_page_url)
                VALUES (1, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    executed_at = excluded.executed_at,
                    last_page_url = excluded.last_page_url
                """,
                (state.executed_at, state.last_page_url),
            )
        logger.info("Execution saved at {} with last page {}", state.executed_at, state.last_page_url)

    def _upsert(self, connection: sqlite3.Connection, raw: dict) -> bool:
        quote_id = text_hash(raw["text"])
        row = connection.execute(
            "SELECT document FROM quotes WHERE id = ?",
            (quote_id,),
        ).fetchone()
        previous = json.loads(row[0]) if row else None
        quote = _quote_to_store(raw, self._clock, previous)
        if quote is None:
            return False
        connection.execute(
            """
            INSERT INTO quotes (id, document)
            VALUES (?, ?)
            ON CONFLICT(id) DO UPDATE SET document = excluded.document
            """,
            (quote.id, json.dumps(quote.document(), ensure_ascii=False)),
        )
        return True

    @contextmanager
    def _session(self):
        connection = sqlite3.connect(self.path)
        try:
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()


class MongoQuoteStorage(QuoteStorage):

    def __init__(self, uri: str, database: str, clock=None, collection=None, execution=None):
        self._clock = clock or (lambda: datetime.now(timezone.utc))
        if collection is None:
            try:
                from pymongo import MongoClient
            except ImportError as error:
                raise RuntimeError("pymongo is required when STORAGE=mongodb") from error
            database_ref = MongoClient(uri)[database]
            collection = database_ref["quotes"]
            execution = database_ref["execution"]
        self._quotes = collection
        self._execution = execution
        self._quotes.create_index("id", unique=True)

    def save(self, quotes: list[dict]) -> int:
        if not quotes:
            return 0
        stored = 0
        for raw in quotes:
            quote_id = text_hash(raw["text"])
            previous = self._quotes.find_one({"_id": quote_id})
            quote = _quote_to_store(raw, self._clock, previous)
            if quote is None:
                continue
            document = quote.document()
            document["_id"] = quote.id
            self._quotes.replace_one({"_id": quote.id}, document, upsert=True)
            stored += 1
        logger.info("Stored {} quotes", stored)
        return stored

    def execution(self) -> dict | None:
        document = self._execution.find_one({"_id": "current"})
        if not document:
            return None
        return Execution(
            executed_at=document["executed_at"],
            last_page_url=document.get("last_page_url"),
        ).document()

    def save_execution(self, last_page_url: str | None) -> None:
        state = Execution(executed_at=self._clock().isoformat(), last_page_url=last_page_url)
        document = state.document()
        document["_id"] = "current"
        self._execution.replace_one({"_id": "current"}, document, upsert=True)
        logger.info("Execution saved at {} with last page {}", state.executed_at, state.last_page_url)


def build_quote_storage() -> QuoteStorage:
    from config import STORAGE

    if STORAGE == "sqlite":
        from config import SQLITE_PATH
        return SqliteQuoteStorage(SQLITE_PATH)
    if STORAGE == "mongodb":
        from config import MONGODB_DATABASE, MONGODB_URI
        if not MONGODB_URI or not MONGODB_DATABASE:
            raise RuntimeError("MONGODB_URI and MONGODB_DATABASE are required when STORAGE=mongodb")
        return MongoQuoteStorage(MONGODB_URI, MONGODB_DATABASE)
    raise RuntimeError(f"Unsupported STORAGE: {STORAGE}")


def _quote_to_store(raw: dict, clock, previous: dict | None) -> Quote | None:
    quote = Quote.from_scraped(raw, collected_at="", updated_at="")
    if previous is not None and _same_content(previous, quote.document()):
        return None
    now = clock().isoformat()
    if previous is None:
        quote.collected_at = now
        quote.updated_at = now
        return quote
    quote.collected_at = previous["collected_at"]
    quote.updated_at = now
    return quote


def _same_content(previous: dict, current: dict) -> bool:
    return all(previous.get(field) == current.get(field) for field in ("id", "text", "author", "tags"))
