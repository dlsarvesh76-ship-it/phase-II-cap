"""
Activity Monitoring Routes Blueprint.
Exposes RESTful endpoints for comprehensive system audit trails,
caller personal activity logs, and action type filters.
Base URLs: /api/activity and /api/activities
"""
from flask import Blueprint, request, g
from middleware.auth_middleware import token_required
from middleware.role_middleware import roles_allowed
from services.activity_service import (
    get_filtered_system_activities,
    get_caller_activities,
    get_distinct_action_types_list
)
from utils.response import api_response

activity_bp = Blueprint('activity_bp', __name__)


@activity_bp.route('/system', methods=['GET'])
@token_required
@roles_allowed('admin')
def get_system_activities():
    """
    Administrator endpoint to view global immutable audit logs with pagination and filters.
    Query params: page=1, limit=25, user_type='', action_type='', search=''
    """
    filters = {
        'page': request.args.get('page', 1, type=int),
        'limit': request.args.get('limit', 25, type=int),
        'user_type': request.args.get('user_type', ''),
        'action_type': request.args.get('action_type', ''),
        'search': request.args.get('search', '')
    }
    success, data, status_code = get_filtered_system_activities(filters)
    if not success:
        return api_response(success=False, message=data, error="AUDIT_ERROR", status_code=status_code)

    return api_response(success=True, data=data, message="System activity logs retrieved.", status_code=status_code)


@activity_bp.route('/my', methods=['GET'])
@token_required
def get_my_activities():
    """Retrieve activity log for the currently authenticated caller."""
    user = g.current_user
    limit = request.args.get('limit', 25, type=int)
    success, activities, status_code = get_caller_activities(user['role'], user['user_id'], limit)
    if not success:
        return api_response(success=False, message=activities, error="AUDIT_ERROR", status_code=status_code)

    return api_response(success=True, data=activities, message="Your activity log loaded.", status_code=status_code)


@activity_bp.route('/action-types', methods=['GET'])
@token_required
def get_action_types():
    """Retrieve list of distinct action types recorded across the platform."""
    success, action_types, status_code = get_distinct_action_types_list()
    if not success:
        return api_response(success=False, message=action_types, error="RETRIEVAL_ERROR", status_code=status_code)

    return api_response(success=True, data=action_types, message="Action types retrieved.", status_code=status_code)
