import os
import time

from flask import Flask, request

from config import JOB_STRATEGY, STORAGE, WEBSOCKET_HOST, WEBSOCKET_PORT
from controllers.docs_controller import docs_bp
from controllers.health_controller import health_bp
from controllers.quotes_controller import quotes_bp
from controllers.scraping_controller import scraping_bp
from jobs.scraping_job import build_job
from metrics import bind, observe_request
from models.quote_repository import build_repository
from websocket_server import start_status_server


def create_app(repository=None, storage: str | None = None, job=None, start_websocket: bool = False) -> Flask:
    app = Flask(__name__)
    app.config["REPOSITORY"] = repository or build_repository()
    app.config["STORAGE"] = storage or STORAGE
    app.config["JOB"] = job or build_job()
    app.config["JOB_STRATEGY"] = JOB_STRATEGY
    bind(app.config["REPOSITORY"], app.config["STORAGE"])
    app.register_blueprint(quotes_bp)
    app.register_blueprint(health_bp)
    app.register_blueprint(scraping_bp)
    app.register_blueprint(docs_bp)

    @app.before_request
    def _start_timer():
        request.environ["metrics_start"] = time.perf_counter()

    @app.after_request
    def _record_request(response):
        observe_request(request, response)
        return response
    if start_websocket:
        try:
            start_status_server(app.config["REPOSITORY"], WEBSOCKET_HOST, WEBSOCKET_PORT)
        except OSError:
            app.logger.warning("WebSocket status server is unavailable")
    return app


if __name__ == "__main__":
    app = create_app(start_websocket=True)
    app.run(host=os.environ.get("API_HOST", "127.0.0.1"), port=int(os.environ.get("API_PORT", "5000")))
