"""
Employee Routes Blueprint.
Exposes RESTful endpoints for Bank Staff to log in, view institutional performance,
manage bank-specific policies (CRUD), and monitor client activity.
Base URLs: /api/employee and /api/employees
"""
from flask import Blueprint, request, g
from middleware.auth_middleware import token_required
from middleware.role_middleware import roles_allowed
from services.auth_service import authenticate_user
from services.activity_service import log_user_activity
from services.employee_service import (
    get_employee_by_id,
    get_employee_dashboard_data,
    get_employee_policies,
    get_employee_activity_stream,
    create_employee_policy,
    update_employee_policy,
    delete_employee_policy,
    get_bank_policy_analytics
)
from utils.response import api_response

employee_bp = Blueprint('employee_bp', __name__)


@employee_bp.route('/login', methods=['POST'])
def employee_login():
    """
    Dedicated login endpoint for bank staff.
    Body: { identifier (email or employee_code), password }
    """
    data = request.get_json(silent=True) or {}
    identifier = data.get('identifier') or data.get('email') or data.get('employee_code')
    password = data.get('password')

    if not identifier or not password:
        return api_response(success=False, message="Employee identifier and password are required.", status_code=400)

    success, result, status_code = authenticate_user(identifier, password, 'employee')
    if not success:
        return api_response(success=False, message=result, error="LOGIN_FAILED", status_code=status_code)

    return api_response(success=True, data=result, message="Bank employee authenticated successfully.", status_code=200)


@employee_bp.route('/profile', methods=['GET'])
@token_required
@roles_allowed('employee')
def get_profile():
    """Retrieve full authenticated employee profile and bank institution details."""
    employee_id = g.current_user['user_id']
    employee = get_employee_by_id(employee_id)
    if not employee:
        return api_response(success=False, message="Employee profile not found.", status_code=404)
    return api_response(success=True, data=employee.to_dict(), message="Employee profile loaded.", status_code=200)


@employee_bp.route('/dashboard', methods=['GET'])
@token_required
@roles_allowed('employee')
def get_dashboard():
    """Retrieve operational dashboard data for the employee's bank."""
    employee_id = g.current_user['user_id']
    success, data, status_code = get_employee_dashboard_data(employee_id)
    if not success:
        return api_response(success=False, message=data, error="DASHBOARD_ERROR", status_code=status_code)
    return api_response(success=True, data=data, message="Employee dashboard loaded successfully.", status_code=200)


@employee_bp.route('/policies', methods=['GET'])
@token_required
@roles_allowed('employee')
def list_policies():
    """List all policies managed by the employee's affiliated bank."""
    employee_id = g.current_user['user_id']
    success, policies, status_code = get_employee_policies(employee_id)
    if not success:
        return api_response(success=False, message=policies, error="RETRIEVAL_ERROR", status_code=status_code)
    return api_response(success=True, data=policies, message="Bank policies retrieved successfully.", status_code=200)


@employee_bp.route('/policies', methods=['POST'])
@token_required
@roles_allowed('employee')
def create_policy():
    """Create a new policy strictly bound to the employee's bank."""
    employee_id = g.current_user['user_id']
    data = request.get_json(silent=True) or {}
    success, result, status_code = create_employee_policy(employee_id, data)
    if not success:
        return api_response(success=False, message=result, error="POLICY_CREATION_FAILED", status_code=status_code)
    return api_response(success=True, data=result, message="Banking policy registered successfully.", status_code=201)


@employee_bp.route('/policies/<int:policy_id>', methods=['PUT'])
@token_required
@roles_allowed('employee')
def update_policy(policy_id: int):
    """Update policy specifications (enforces bank ownership)."""
    employee_id = g.current_user['user_id']
    data = request.get_json(silent=True) or {}
    success, result, status_code = update_employee_policy(employee_id, policy_id, data)
    if not success:
        return api_response(success=False, message=result, error="POLICY_UPDATE_FAILED", status_code=status_code)
    return api_response(success=True, data=result, message="Banking policy updated successfully.", status_code=200)


@employee_bp.route('/policies/<int:policy_id>', methods=['DELETE'])
@token_required
@roles_allowed('employee')
def delete_policy(policy_id: int):
    """Archive a policy belonging to the employee's bank."""
    employee_id = g.current_user['user_id']
    success, message, status_code = delete_employee_policy(employee_id, policy_id)
    if not success:
        return api_response(success=False, message=message, error="DELETE_FAILED", status_code=status_code)
    return api_response(success=True, message=message, status_code=200)


@employee_bp.route('/activity', methods=['GET'])
@employee_bp.route('/client-activity', methods=['GET'])
@token_required
@roles_allowed('employee')
def get_activity():
    """Stream of client actions on the employee's bank policies."""
    employee_id = g.current_user['user_id']
    limit = request.args.get('limit', 50, type=int)
    success, activities, status_code = get_employee_activity_stream(employee_id, limit=limit)
    if not success:
        return api_response(success=False, message=activities, error="ACTIVITY_ERROR", status_code=status_code)
    return api_response(success=True, data=activities, message="Client activity stream loaded.", status_code=200)


@employee_bp.route('/analytics/policies', methods=['GET'])
@token_required
@roles_allowed('employee')
def get_policy_analytics():
    """Retrieve per-policy analytics for the employee's bank."""
    employee_id = g.current_user['user_id']
    success, data, status_code = get_bank_policy_analytics(employee_id)
    if not success:
        return api_response(success=False, message=data, error="ANALYTICS_ERROR", status_code=status_code)
    return api_response(success=True, data=data, message="Policy analytics compiled.", status_code=status_code)


@employee_bp.route('/logout', methods=['POST'])
@token_required
@roles_allowed('employee')
def logout():
    """Employee logout."""
    current_user = g.current_user
    log_user_activity('employee', current_user.get('user_id'), 'LOGOUT', f"Employee {current_user.get('email')} logged out.")
    return api_response(success=True, message="Employee logged out successfully.", status_code=200)
