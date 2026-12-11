import os
from pathlib import Path

from dotenv import dotenv_values

BASE_DIR = Path(__file__).resolve().parent
_file = dotenv_values(BASE_DIR / ".env")


def _value(name: str) -> str | None:
    current = _file.get(name)
    if current:
        return current
    for key in (name, name.upper()):
        current = os.environ.get(key)
        if current:
            return current
    return None


def _required(name: str) -> str:
    value = _value(name)
    if value is None or value == "":
        raise RuntimeError(f"Missing environment variable: {name}")
    return value


def _path(value: str) -> str:
    path = Path(value)
    if not path.is_absolute():
        path = (BASE_DIR / path).resolve()
    return str(path)


STORAGE = (_value("STORAGE") or "sqlite").strip().lower()
SQLITE_PATH = _path(_required("SQLITE_PATH"))
MONGODB_URI = _value("MONGODB_URI") or ""
MONGODB_DATABASE = _value("MONGODB_DATABASE") or ""
JOB_STRATEGY = (_value("JOB_STRATEGY") or "local").strip().lower()
PYTHON_PATH = _path(_required("PYTHON_PATH"))
PROJECT_ROOT = _path(_required("PROJECT_ROOT"))
WEBSOCKET_HOST = _value("WEBSOCKET_HOST") or "127.0.0.1"
WEBSOCKET_PORT = int(_value("WEBSOCKET_PORT") or "8765")
WEBSOCKET_URL = f"ws://{WEBSOCKET_HOST}:{WEBSOCKET_PORT}"
