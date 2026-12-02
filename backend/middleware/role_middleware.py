"""
Role-Based Access Control (RBAC) Middleware.
Restricts endpoint access to specific roles ('client', 'employee', 'admin').
"""
from functools import wraps
from flask import g
from utils.helpers import api_response

def roles_allowed(*allowed_roles):
    """
    Ensure the authenticated user possesses one of the authorized roles.
    Usage:
        @token_required
        @roles_allowed('admin', 'employee')
        def restricted_view():
            ...
    """
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            current_user = getattr(g, 'current_user', None)
            if not current_user:
                return api_response(
                    success=False,
                    message="Authentication identity required.",
                    error="AUTHENTICATION_REQUIRED",
                    status_code=401
                )
                
            user_role = current_user.get('role')
            if user_role not in allowed_roles:
                return api_response(
                    success=False,
                    message=f"Access denied. Required role: {', '.join(allowed_roles)}. Your role: {user_role}",
                    error="FORBIDDEN_INSUFFICIENT_PERMISSIONS",
                    status_code=403
                )
                
            return f(*args, **kwargs)
        return decorated_function
    return decorator
