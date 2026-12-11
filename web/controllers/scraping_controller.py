from uuid import uuid4

from flask import Blueprint, current_app

from models.quote_repository import new_execution
from views.json_view import error, ok

scraping_bp = Blueprint("scraping", __name__)


@scraping_bp.post("/scraping")
def start_scraping():
    repository = current_app.config["REPOSITORY"]
    execution = new_execution(uuid4().hex, current_app.config["JOB_STRATEGY"])
    repository.create_execution(execution)
    try:
        current_app.config["JOB"].start(execution["id"])
    except Exception as failure:
        repository.update_execution(execution["id"], {"status": "failed", "error": str(failure)})
        return error(str(failure), 400)
    return ok({"id": execution["id"], "status": "pending"}, 201)


@scraping_bp.get("/scraping/<execution_id>")
def get_scraping(execution_id: str):
    execution = current_app.config["REPOSITORY"].get_execution(execution_id)
    if not execution:
        return error("execução não encontrada", 404)
    return ok(execution)
