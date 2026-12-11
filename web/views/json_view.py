from flask import jsonify


def ok(payload: dict, status: int = 200):
    return jsonify(payload), status


def error(message: str, status: int):
    return jsonify({"error": message}), status
