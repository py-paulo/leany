import json
import sqlite3
from abc import ABC, abstractmethod
from datetime import datetime, timezone
from pathlib import Path


class QuoteRepository(ABC):

    @abstractmethod
    def ping(self) -> bool:
        pass

    @abstractmethod
    def list_documents(self) -> list[dict]:
        pass

    @abstractmethod
    def find(self, quote_id: str) -> dict | None:
        pass

    @abstractmethod
    def create_execution(self, document: dict) -> dict:
        pass

    @abstractmethod
    def get_execution(self, execution_id: str) -> dict | None:
        pass

    @abstractmethod
    def update_execution(self, execution_id: str, fields: dict) -> dict | None:
        pass

    @abstractmethod
    def list_executions(self) -> list[dict]:
        pass

    def search(self, author: str | None, tag: str | None, text: str | None, sort: str, order: str, page: int, per_page: int) -> tuple[list[dict], int]:
        documents = [
            document
            for document in self.list_documents()
            if _matches(document, author, tag, text)
        ]
        documents.sort(key=lambda document: _sort_value(document, sort), reverse=order == "desc")
        start = (page - 1) * per_page
        return documents[start:start + per_page], len(documents)


class SqliteQuoteRepository(QuoteRepository):

    def __init__(self, path: str):
        self.path = path

    def ping(self) -> bool:
        if not Path(self.path).is_file():
            return False
        connection = sqlite3.connect(self.path)
        try:
            connection.execute("SELECT 1 FROM quotes LIMIT 1")
            return True
        except sqlite3.Error:
            return False
        finally:
            connection.close()

    def list_documents(self) -> list[dict]:
        connection = sqlite3.connect(self.path)
        try:
            rows = connection.execute("SELECT document FROM quotes").fetchall()
        finally:
            connection.close()
        return [json.loads(row[0]) for row in rows]

    def find(self, quote_id: str) -> dict | None:
        connection = sqlite3.connect(self.path)
        try:
            row = connection.execute(
                "SELECT document FROM quotes WHERE id = ?",
                (quote_id,),
            ).fetchone()
        finally:
            connection.close()
        if not row:
            return None
        return json.loads(row[0])

    def create_execution(self, document: dict) -> dict:
        with self._connect() as connection:
            connection.execute(
                "INSERT INTO executions (id, document) VALUES (?, ?)",
                (document["id"], json.dumps(document)),
            )
        return document

    def get_execution(self, execution_id: str) -> dict | None:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT document FROM executions WHERE id = ?",
                (execution_id,),
            ).fetchone()
        if not row:
            return None
        return json.loads(row[0])

    def update_execution(self, execution_id: str, fields: dict) -> dict | None:
        current = self.get_execution(execution_id)
        if current is None:
            return None
        document = merge_execution(current, fields)
        with self._connect() as connection:
            connection.execute(
                "UPDATE executions SET document = ? WHERE id = ?",
                (json.dumps(document), execution_id),
            )
        return document

    def list_executions(self) -> list[dict]:
        with self._connect() as connection:
            rows = connection.execute("SELECT document FROM executions").fetchall()
        return [json.loads(row[0]) for row in rows]

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.path)
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS executions (
                id TEXT PRIMARY KEY,
                document TEXT NOT NULL
            )
            """
        )
        return _ClosingConnection(connection)


class MongoQuoteRepository(QuoteRepository):

    def __init__(self, uri: str, database: str, collection=None, executions=None):
        if collection is None:
            from pymongo import MongoClient
            database_ref = MongoClient(uri)[database]
            collection = database_ref["quotes"]
            executions = database_ref["executions"]
        self._quotes = collection
        self._executions = executions

    def ping(self) -> bool:
        try:
            self._quotes.database.client.admin.command("ping")
            return True
        except Exception:
            return False

    def list_documents(self) -> list[dict]:
        return [_public_document(document) for document in self._quotes.find()]

    def find(self, quote_id: str) -> dict | None:
        document = self._quotes.find_one({"_id": quote_id})
        if not document:
            return None
        return _public_document(document)

    def create_execution(self, document: dict) -> dict:
        stored = dict(document)
        stored["_id"] = document["id"]
        self._executions.replace_one({"_id": document["id"]}, stored, upsert=True)
        return document

    def get_execution(self, execution_id: str) -> dict | None:
        document = self._executions.find_one({"_id": execution_id})
        if not document:
            return None
        return _public_document(document)

    def update_execution(self, execution_id: str, fields: dict) -> dict | None:
        current = self.get_execution(execution_id)
        if current is None:
            return None
        document = merge_execution(current, fields)
        stored = dict(document)
        stored["_id"] = execution_id
        self._executions.replace_one({"_id": execution_id}, stored, upsert=True)
        return document

    def list_executions(self) -> list[dict]:
        if self._executions is None:
            return []
        return [_public_document(document) for document in self._executions.find()]


def build_repository() -> QuoteRepository:
    from config import MONGODB_DATABASE, MONGODB_URI, SQLITE_PATH, STORAGE

    if STORAGE == "sqlite":
        return SqliteQuoteRepository(SQLITE_PATH)
    if STORAGE == "mongodb":
        if not MONGODB_URI or not MONGODB_DATABASE:
            raise RuntimeError("MONGODB_URI and MONGODB_DATABASE are required when STORAGE=mongodb")
        return MongoQuoteRepository(MONGODB_URI, MONGODB_DATABASE)
    raise RuntimeError(f"Unsupported STORAGE: {STORAGE}")


def _matches(document: dict, author: str | None, tag: str | None, text: str | None) -> bool:
    if author and document["author"]["name"].casefold() != author.casefold():
        return False
    if tag and tag.casefold() not in {item["name"].casefold() for item in document["tags"]}:
        return False
    if text and text.casefold() not in document["text"].casefold():
        return False
    return True


def _sort_value(document: dict, sort: str):
    if sort == "author":
        return document["author"]["name"].casefold()
    if sort == "text":
        return document["text"].casefold()
    return document.get(sort) or ""


def new_execution(execution_id: str, strategy: str) -> dict:
    return {
        "id": execution_id,
        "status": "pending",
        "started_at": None,
        "finished_at": None,
        "pages_processed": 0,
        "records_found": 0,
        "records_stored": 0,
        "errors": [],
        "strategy": strategy,
    }


def merge_execution(current: dict, fields: dict) -> dict:
    updated = dict(current)
    error = fields.get("error")
    for key, value in fields.items():
        if key in {"execution_id", "error"} or value is None:
            continue
        updated[key] = value
    if error:
        updated["errors"] = [*updated.get("errors", []), error]
    now = datetime.now(timezone.utc).isoformat()
    if updated.get("status") == "running" and not updated.get("started_at"):
        updated["started_at"] = now
    if updated.get("status") in {"completed", "failed"} and not updated.get("finished_at"):
        updated["finished_at"] = now
    return updated


class _ClosingConnection:
    def __init__(self, connection: sqlite3.Connection):
        self._connection = connection

    def __enter__(self) -> sqlite3.Connection:
        return self._connection

    def __exit__(self, exc_type, exc, traceback) -> None:
        if exc_type is None:
            self._connection.commit()
        else:
            self._connection.rollback()
        self._connection.close()


def _public_document(document: dict) -> dict:
    public = dict(document)
    public.pop("_id", None)
    return public
