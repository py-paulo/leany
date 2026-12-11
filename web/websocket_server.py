import json
import threading

from loguru import logger
from websockets.exceptions import ConnectionClosed
from websockets.sync.server import serve


def handle_status_message(repository, raw: str) -> None:
    payload = json.loads(raw)
    repository.update_execution(payload["execution_id"], payload)


def serve_job_connection(repository, connection) -> None:
    try:
        for raw in connection:
            handle_status_message(repository, raw)
    except ConnectionClosed:
        logger.info("Job encerrado")


def start_status_server(repository, host: str, port: int) -> None:
    def handler(connection):
        serve_job_connection(repository, connection)

    server = serve(handler, host, port)

    def run():
        with server:
            server.serve_forever()

    threading.Thread(target=run, name="scraping-status", daemon=True).start()
