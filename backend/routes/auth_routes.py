"""
Authentication Routes Blueprint.
Exposes endpoints for Client Registration, Multi-Role Login, Logout, and Token Verification.
Base URL: /api/auth
"""
from flask import Blueprint, request, g
from services.auth_service import register_client, authenticate_user, get_current_user_profile
from services.activity_service import log_user_activity
from middleware.auth_middleware import token_required
from utils.helpers import api_response

auth_bp = Blueprint('auth_bp', __name__)

@auth_bp.route('/register', methods=['POST'])
def register():
    """
    Register a new client account.
    Expects JSON body: { full_name, email, phone, password, date_of_birth, occupation, annual_income, address }
    """
    data = request.get_json(silent=True)
    if not data:
        return api_response(
            success=False,
            message="Invalid request. JSON body is required.",
            error="BAD_REQUEST",
            status_code=400
        )

    success, result, status_code = register_client(data)
    if not success:
        return api_response(
            success=False,
            message=result if isinstance(result, str) else "Registration failed.",
            error="REGISTRATION_FAILED",
            status_code=status_code
        )

    return api_response(
        success=True,
        data=result,
        message="Client account registered successfully.",
        status_code=201
    )


@auth_bp.route('/login', methods=['POST'])
def login():
    """
    Authenticate user across roles ('client', 'employee', 'admin').
    Expects JSON body: { identifier, password, role }
    """
    data = request.get_json(silent=True)
    if not data:
        return api_response(
            success=False,
            message="Invalid request. JSON body is required.",
            error="BAD_REQUEST",
            status_code=400
        )

    identifier = data.get('identifier') or data.get('email') or data.get('employee_code') or data.get('username')
    password = data.get('password')
    role = data.get('role', 'client')

    success, result, status_code = authenticate_user(identifier, password, role)
    if not success:
        return api_response(
            success=False,
            message=result if isinstance(result, str) else "Authentication failed.",
            error="LOGIN_FAILED",
            status_code=status_code
        )

    return api_response(
        success=True,
        data=result,
        message=f"{role.capitalize()} authenticated successfully.",
        status_code=200
    )


@auth_bp.route('/logout', methods=['POST'])
@token_required
def logout():
    """
    Invalidate current authenticated session and record logout activity.
    """
    current_user = g.current_user
    log_user_activity(
        current_user.get('role'),
        current_user.get('user_id'),
        'LOGOUT',
        f"{current_user.get('role').capitalize()} user ({current_user.get('email')}) logged out."
    )
    return api_response(
        success=True,
        message="Logged out successfully.",
        status_code=200
    )


@auth_bp.route('/me', methods=['GET'])
@token_required
def get_current_user():
    """
    Verify current session token and return user profile information.
    """
    current_user = g.current_user
    success, profile, status_code = get_current_user_profile(
        current_user.get('user_id'),
        current_user.get('role')
    )
    if not success:
        return api_response(
            success=False,
            message="Could not retrieve profile.",
            error=profile,
            status_code=status_code
        )

    return api_response(
        success=True,
        data=profile,
        message="User profile retrieved successfully.",
        status_code=200
    )
