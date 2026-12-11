import json
from pathlib import Path

from flask import Blueprint, jsonify, render_template

docs_bp = Blueprint("docs", __name__)
_SPEC = json.loads((Path(__file__).resolve().parents[1] / "openapi.json").read_text(encoding="utf-8"))


@docs_bp.get("/docs")
def swagger_ui():
    return render_template("swagger.html")


@docs_bp.get("/openapi.json")
def openapi_spec():
    return jsonify(_SPEC)
