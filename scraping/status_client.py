import json
import os
import sys


class StatusClient:

    def __init__(self, execution_id: str, websocket_url: str = "", connector=None, fallback=None):
        self.execution_id = execution_id
        self._connection = None
        self._fallback = fallback
        if not websocket_url:
            return
        connect = connector or _connect
        try:
            self._connection = connect(websocket_url)
        except Exception:
            self._connection = None

    def send(self, **payload) -> None:
        message = {"execution_id": self.execution_id, **payload}
        if self._connection is not None:
            try:
                self._connection.send(json.dumps(message))
                return
            except Exception:
                self._connection = None
        if self._fallback:
            self._fallback(message)

    def close(self) -> None:
        connection = self._connection
        self._connection = None
        if connection is None:
            return
        try:
            connection.close()
        except Exception:
            return


def _connect(websocket_url: str):
    from websockets.sync.client import connect
    return connect(websocket_url, open_timeout=2)


def database_fallback(message: dict) -> None:
    web_root = os.environ.get("WEB_ROOT")
    if not web_root:
        return
    if web_root not in sys.path:
        sys.path.insert(0, web_root)
    from models.quote_repository import build_repository  # pyright: ignore[reportMissingImports]
    build_repository().update_execution(message["execution_id"], message)
