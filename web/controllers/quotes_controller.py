import re

from flask import Blueprint, current_app, request

from views.json_view import error, ok

quotes_bp = Blueprint("quotes", __name__)
_HASH = re.compile(r"^[0-9a-fA-F]{32}$")
_SORT_FIELDS = {"text", "author", "collected_at", "updated_at"}
_PAGE_LIMIT = 5


@quotes_bp.get("/quotes")
def list_quotes():
    params, failure = _query_params()
    if failure:
        return failure
    documents, total = current_app.config["REPOSITORY"].search(**params)
    return ok({
        "data": documents,
        "page": params["page"],
        "per_page": params["per_page"],
        "total": total,
    })


@quotes_bp.get("/quotes/<quote_hash>")
def get_quote(quote_hash: str):
    if not _HASH.fullmatch(quote_hash):
        return error("hash deve ter 32 caracteres hexadecimais", 400)
    document = current_app.config["REPOSITORY"].find(quote_hash.lower())
    if not document:
        return error("citação não encontrada", 404)
    return ok(document)


def _query_params():
    page, page_error = _positive_int("page", 1)
    if page_error:
        return None, page_error
    per_page, per_page_error = _positive_int("per_page", _PAGE_LIMIT)
    if per_page_error:
        return None, per_page_error
    if per_page > _PAGE_LIMIT:
        return None, error("per_page deve ser no máximo 5", 400)
    sort = request.args.get("sort", "collected_at")
    if sort not in _SORT_FIELDS:
        return None, error("sort deve ser text, author, collected_at ou updated_at", 400)
    order = request.args.get("order", "asc")
    if order not in {"asc", "desc"}:
        return None, error("order deve ser asc ou desc", 400)
    return {
        "author": request.args.get("author") or None,
        "tag": request.args.get("tag") or None,
        "text": request.args.get("q") or None,
        "sort": sort,
        "order": order,
        "page": page,
        "per_page": per_page,
    }, None


def _positive_int(name: str, default: int):
    raw = request.args.get(name)
    if raw is None or raw == "":
        return default, None
    if not raw.isdigit() or int(raw) < 1:
        return None, error(f"{name} deve ser um inteiro maior que zero", 400)
    return int(raw), None
