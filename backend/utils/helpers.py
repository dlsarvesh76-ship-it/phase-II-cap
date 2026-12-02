"""
General Helper Utilities:
- Standardized API Response Envelope & Serialization (delegated to utils/response.py)
- Cryptographic Signed Bearer Token Generator & Validator (delegated to utils/security.py)
- Request Header Extractor Utilities (Client IP & User-Agent)
"""
from flask import request
from utils.response import api_response, serialize_data
from utils.security import generate_auth_token, verify_auth_token

def get_client_ip() -> str:
    """Extract client IP address from proxy headers or remote_addr."""
    try:
        if request and request.headers.get('X-Forwarded-For'):
            return request.headers.get('X-Forwarded-For').split(',')[0].strip()
        if request and request.remote_addr:
            return request.remote_addr
    except Exception:
        pass
    return '127.0.0.1'

def get_user_agent() -> str:
    """Extract sanitized User-Agent header."""
    try:
        if request and request.headers.get('User-Agent'):
            return request.headers.get('User-Agent')[:250]
    except Exception:
        pass
    return 'Unknown'

__all__ = [
    'api_response',
    'serialize_data',
    'generate_auth_token',
    'verify_auth_token',
    'get_client_ip',
    'get_user_agent'
]
