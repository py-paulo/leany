from flask import Blueprint, Response, current_app, request

from metrics import CONTENT_TYPE_LATEST, render
from views.json_view import error, ok

health_bp = Blueprint("health", __name__)


@health_bp.get("/health")
def health():
    if _wants_json():
        return _json_health()
    body = render()
    return Response(body, status=200, mimetype="text/plain", headers={"Content-Type": CONTENT_TYPE_LATEST})


def _json_health():
    repository = current_app.config["REPOSITORY"]
    if not repository.ping():
        return error("banco de dados indisponível", 503)
    return ok({"status": "ok", "storage": current_app.config["STORAGE"]})


def _wants_json() -> bool:
    return "application/json" in request.headers.get("Accept", "")
