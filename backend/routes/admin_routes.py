"""
Administrator Routes Blueprint.
Exposes RESTful endpoints for Platform Governance, User Lifecycle Management,
Directory Listings, Statistics, and Analytical Reports.
Base URL: /api/admin
"""
from flask import Blueprint, request, g
from middleware.auth_middleware import token_required
from middleware.role_middleware import roles_allowed
from services.admin_service import (
    get_admin_dashboard_data,
    get_admin_statistics,
    get_clients_directory,
    set_client_status,
    get_employees_directory,
    provision_new_employee,
    set_employee_status,
    get_banks_directory,
    get_reports_data,
    get_policy_analytics
)
from utils.response import api_response

admin_bp = Blueprint('admin_bp', __name__)


@admin_bp.route('/dashboard', methods=['GET'])
@token_required
@roles_allowed('admin')
def get_dashboard():
    """Retrieve platform overview KPIs, recent registrations, and audit logs."""
    success, data, status_code = get_admin_dashboard_data()
    if not success:
        return api_response(success=False, message=data, error="DASHBOARD_ERROR", status_code=status_code)
    return api_response(success=True, data=data, message="Administrator dashboard loaded.", status_code=status_code)


@admin_bp.route('/statistics', methods=['GET'])
@token_required
@roles_allowed('admin')
def get_statistics():
    """Retrieve statistical metrics: Total clients, employees, policies, ratings, reviews."""
    success, data, status_code = get_admin_statistics()
    if not success:
        return api_response(success=False, message=data, error="STATISTICS_ERROR", status_code=status_code)
    return api_response(success=True, data=data, message="System statistics retrieved.", status_code=status_code)


@admin_bp.route('/users/clients', methods=['GET'])
@admin_bp.route('/clients', methods=['GET'])
@token_required
@roles_allowed('admin')
def list_clients():
    """Retrieve full directory of registered retail clients."""
    success, clients, status_code = get_clients_directory()
    if not success:
        return api_response(success=False, message=clients, error="RETRIEVAL_ERROR", status_code=status_code)
    return api_response(success=True, data=clients, message="Client directory retrieved.", status_code=status_code)


@admin_bp.route('/users/clients/<int:client_id>/status', methods=['PUT'])
@admin_bp.route('/clients/<int:client_id>/status', methods=['PUT'])
@token_required
@roles_allowed('admin')
def update_client_status(client_id: int):
    """Update client status ('active' or 'suspended')."""
    data = request.get_json(silent=True) or {}
    new_status = data.get('status')
    admin_id = g.current_user['user_id']
    success, msg, status_code = set_client_status(client_id, new_status, admin_id)
    if not success:
        return api_response(success=False, message=msg, error="STATUS_UPDATE_FAILED", status_code=status_code)
    return api_response(success=True, message=msg, status_code=status_code)


@admin_bp.route('/users/employees', methods=['GET'])
@admin_bp.route('/employees', methods=['GET'])
@token_required
@roles_allowed('admin')
def list_employees():
    """Retrieve full directory of bank staff across all institutions."""
    success, employees, status_code = get_employees_directory()
    if not success:
        return api_response(success=False, message=employees, error="RETRIEVAL_ERROR", status_code=status_code)
    return api_response(success=True, data=employees, message="Employee directory retrieved.", status_code=status_code)


@admin_bp.route('/users/employees', methods=['POST'])
@admin_bp.route('/employees', methods=['POST'])
@token_required
@roles_allowed('admin')
def create_employee():
    """Provision a new bank staff account."""
    data = request.get_json(silent=True) or {}
    admin_id = g.current_user['user_id']
    success, result, status_code = provision_new_employee(data, admin_id)
    if not success:
        return api_response(success=False, message=result, error="PROVISIONING_FAILED", status_code=status_code)
    return api_response(success=True, data=result, message="Bank employee account created successfully.", status_code=status_code)


@admin_bp.route('/users/employees/<int:employee_id>/status', methods=['PUT'])
@admin_bp.route('/employees/<int:employee_id>/status', methods=['PUT'])
@token_required
@roles_allowed('admin')
def update_employee_status(employee_id: int):
    """Update employee status ('active' or 'suspended')."""
    data = request.get_json(silent=True) or {}
    new_status = data.get('status')
    admin_id = g.current_user['user_id']
    success, msg, status_code = set_employee_status(employee_id, new_status, admin_id)
    if not success:
        return api_response(success=False, message=msg, error="STATUS_UPDATE_FAILED", status_code=status_code)
    return api_response(success=True, message=msg, status_code=status_code)


@admin_bp.route('/banks', methods=['GET'])
@token_required
@roles_allowed('admin')
def list_banks():
    """Retrieve list of partner commercial banks."""
    success, banks, status_code = get_banks_directory()
    if not success:
        return api_response(success=False, message=banks, error="RETRIEVAL_ERROR", status_code=status_code)
    return api_response(success=True, data=banks, message="Banks loaded.", status_code=status_code)


@admin_bp.route('/reports', methods=['GET'])
@admin_bp.route('/reports/summary', methods=['GET'])
@token_required
@roles_allowed('admin')
def get_reports():
    """Generate aggregate breakdown reports by bank and policy category."""
    success, reports, status_code = get_reports_data()
    if not success:
        return api_response(success=False, message=reports, error="REPORT_ERROR", status_code=status_code)
    return api_response(success=True, data=reports, message="Analytical reports compiled.", status_code=status_code)


@admin_bp.route('/analytics/policies', methods=['GET'])
@token_required
@roles_allowed('admin')
def get_analytics():
    success, data, status_code = get_policy_analytics()
    if not success:
        return api_response(success=False, message=data, error="ANALYTICS_ERROR", status_code=status_code)
    return api_response(success=True, data=data, message="Policy analytics compiled.", status_code=status_code)
