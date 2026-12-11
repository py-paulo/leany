import os

from dotenv import dotenv_values

_file = dotenv_values(".env")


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


URL_BASE = _required("URL_BASE")
USERNAME = _required("username")
PASSWORD = _required("password")
TIMEOUT_RETRIES = int(_required("TIMEOUT_RETRIES"))
TIMEOUT_BASE_DELAY = float(_required("TIMEOUT_BASE_DELAY"))
AUTH_RETRIES = int(_required("AUTH_RETRIES"))
AUTH_INTERVAL = float(_required("AUTH_INTERVAL"))
REQUEST_INTERVAL = float(_required("REQUEST_INTERVAL"))
STORAGE = (_value("STORAGE") or "sqlite").strip().lower()
SQLITE_PATH = _required("SQLITE_PATH")
MONGODB_URI = _value("MONGODB_URI") or ""
MONGODB_DATABASE = _value("MONGODB_DATABASE") or ""
