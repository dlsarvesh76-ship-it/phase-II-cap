"""
Authentication Middleware Decorator.
Validates Bearer token headers and attaches authenticated user identity to Flask request context (g.current_user).
"""
from functools import wraps
from flask import request, g, current_app
from config import get_config
from utils.response import api_response
from utils.security import verify_auth_token

def _get_active_secret_key() -> str:
    """Retrieve secret key from current Flask application context or config."""
    try:
        if current_app and 'SECRET_KEY' in current_app.config:
            return current_app.config['SECRET_KEY']
    except Exception:
        pass
    return get_config().SECRET_KEY

def token_required(f):
    """
    Protect endpoints by requiring a valid, unexpired Bearer token in headers or cookie.
    Sets g.current_user = {'user_id': int, 'role': str, 'email': str, 'exp': int}
    """
    @wraps(f)
    def decorated(*args, **kwargs):
        token = None
        auth_header = request.headers.get('Authorization')
        
        if auth_header and auth_header.startswith('Bearer '):
            token = auth_header.split(' ', 1)[1].strip()
        elif request.cookies.get('auth_token'):
            token = request.cookies.get('auth_token')
            
        if not token:
            return api_response(
                success=False,
                message="Authentication token is missing. Please log in.",
                error="UNAUTHORIZED",
                status_code=401
            )
            
        secret_key = _get_active_secret_key()
        claims = verify_auth_token(token, secret_key)
        if not claims:
            return api_response(
                success=False,
                message="Invalid or expired session token. Please log in again.",
                error="TOKEN_EXPIRED_OR_INVALID",
                status_code=401
            )
            
        g.current_user = claims
        return f(*args, **kwargs)
        
    return decorated

def optional_token(f):
    """
    Attach user identity if token is present, but allow anonymous access if omitted.
    """
    @wraps(f)
    def decorated(*args, **kwargs):
        g.current_user = None
        auth_header = request.headers.get('Authorization')
        token = None
        if auth_header and auth_header.startswith('Bearer '):
            token = auth_header.split(' ', 1)[1].strip()
        elif request.cookies.get('auth_token'):
            token = request.cookies.get('auth_token')
            
        if token:
            secret_key = _get_active_secret_key()
            claims = verify_auth_token(token, secret_key)
            if claims:
                g.current_user = claims
                
        return f(*args, **kwargs)
    return decorated
