"""
Client Routes Blueprint.
Exposes RESTful endpoints for Client Dashboard, Profile Management,
Enrolled Portfolio, and Activity Stream.
Base URLs: /api/client and /api/clients
"""
from flask import Blueprint, request, g
from middleware.auth_middleware import token_required
from middleware.role_middleware import roles_allowed
from services.client_service import (
    get_client_dashboard_data,
    get_client_profile_by_id,
    update_client_profile,
    get_client_enrolled_portfolio,
    get_client_activity_feed
)
from utils.response import api_response

client_bp = Blueprint('client_bp', __name__)

@client_bp.route('/dashboard', methods=['GET'])
@token_required
@roles_allowed('client')
def get_dashboard():
    """Retrieve personalized client dashboard data and metrics."""
    client_id = g.current_user['user_id']
    success, data, status_code = get_client_dashboard_data(client_id)
    if not success:
        return api_response(success=False, message=data, error="DASHBOARD_ERROR", status_code=status_code)
    return api_response(success=True, data=data, message="Client dashboard retrieved successfully.", status_code=status_code)


@client_bp.route('/profile', methods=['GET'])
@token_required
@roles_allowed('client')
def get_profile():
    """Retrieve full profile details for authenticated client."""
    client_id = g.current_user['user_id']
    success, data, status_code = get_client_profile_by_id(client_id)
    if not success:
        return api_response(success=False, message=data, error="PROFILE_NOT_FOUND", status_code=status_code)
    return api_response(success=True, data=data, message="Client profile retrieved successfully.", status_code=status_code)


@client_bp.route('/profile', methods=['PUT'])
@token_required
@roles_allowed('client')
def update_profile():
    """Update profile details for authenticated client."""
    client_id = g.current_user['user_id']
    data = request.get_json(silent=True) or {}
    success, result, status_code = update_client_profile(client_id, data)
    if not success:
        return api_response(success=False, message=result, error="UPDATE_FAILED", status_code=status_code)
    return api_response(success=True, data=result, message="Client profile updated successfully.", status_code=status_code)


@client_bp.route('/my-policies', methods=['GET'])
@token_required
@roles_allowed('client')
def get_my_policies():
    """Canonical client endpoint to retrieve enrolled policies portfolio."""
    client_id = g.current_user['user_id']
    success, policies, status_code = get_client_enrolled_portfolio(client_id)
    if not success:
        return api_response(success=False, message=policies, error="PORTFOLIO_ERROR", status_code=status_code)
    return api_response(success=True, data=policies, message="Enrolled policies portfolio loaded.", status_code=status_code)


@client_bp.route('/activities', methods=['GET'])
@token_required
@roles_allowed('client')
def get_activities():
    """Retrieve recent activity stream for the authenticated client."""
    client_id = g.current_user['user_id']
    limit = request.args.get('limit', 20, type=int)
    success, activities, status_code = get_client_activity_feed(client_id, limit=limit)
    if not success:
        return api_response(success=False, message=activities, error="ACTIVITY_ERROR", status_code=status_code)
    return api_response(success=True, data=activities, message="Recent client activities loaded.", status_code=status_code)
