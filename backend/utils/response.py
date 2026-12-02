"""
Standardized API Response Envelope & Serialization Utility.
Provides uniform JSON responses across all REST API endpoints:
{
    "success": true | false,
    "message": "...",
    "data": { ... } | [ ... ] | null,
    "error": "..." | null
}
"""
from datetime import date, datetime
from decimal import Decimal
from flask import jsonify

def serialize_data(obj):
    """
    Recursively serialize datetime, date, and Decimal objects into JSON-friendly primitives.
    """
    if isinstance(obj, (datetime, date)):
        return obj.isoformat()
    if isinstance(obj, Decimal):
        return float(obj)
    if isinstance(obj, dict):
        return {k: serialize_data(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [serialize_data(item) for item in obj]
    return obj

def api_response(
    success: bool = True,
    data=None,
    message: str = "",
    error=None,
    status_code: int = 200
):
    """
    Build a standardized JSON HTTP response envelope.
    """
    payload = {
        "success": success,
        "message": message,
        "data": serialize_data(data),
        "error": error
    }
    return jsonify(payload), status_code
