# app/utils.py
from flask import jsonify

def bad_request(message="Bad request", details=None):
    """
    Return a standardized 400 JSON response.
    """
    payload = {"error": message}
    if details:
        payload["details"] = details
    return jsonify(payload), 400

def require_fields(data, *fields):
    """
    Validate presence (truthy) of required fields in a dict.
    Returns (True, None) if ok, else (False, "missing fields...").
    """
    if data is None:
        return False, f"Missing JSON body. Required: {', '.join(fields)}"
    missing = [f for f in fields if not data.get(f)]
    if missing:
        return False, f"Missing or empty fields: {', '.join(missing)}"
    return True, None
