"""
Policy Routes Blueprint.
Exposes RESTful endpoints for Public Search with Pagination, Detailed Specifications,
Staff/Admin Policy CRUD, and Canonical Policy Selection.
Base URL: /api/policies
"""
from flask import Blueprint, request, g
from middleware.auth_middleware import token_required, optional_token
from middleware.role_middleware import roles_allowed
from database.db_connection import get_db_cursor
from services.policy_service import (
    search_policies,
    get_policy_by_id,
    create_policy,
    update_policy,
    delete_policy
)
from services.selection_service import enroll_client_in_policy
from services.activity_service import log_user_activity
from utils.response import api_response

policy_bp = Blueprint('policy_bp', __name__)


def _get_employee_bank_id(employee_id: int) -> int | None:
    """Internal helper to retrieve employee's affiliated bank_id."""
    try:
        with get_db_cursor(commit=False) as cursor:
            cursor.execute("SELECT bank_id FROM employees WHERE employee_id = %s;", (employee_id,))
            row = cursor.fetchone()
            return row['bank_id'] if row else None
    except Exception:
        return None


@policy_bp.route('', methods=['GET'])
@policy_bp.route('/search', methods=['GET'])
@optional_token
def list_and_search_policies():
    """
    Discover, search, and filter banking policies with pagination.
    Query params: bank, bank_id, policy_type, keyword, min_rate, max_rate, sort_by, page, limit
    """
    filters = {
        'bank_id': request.args.get('bank_id'),
        'bank': request.args.get('bank'),
        'policy_type': request.args.get('policy_type') or request.args.get('type'),
        'keyword': request.args.get('keyword') or request.args.get('q') or request.args.get('query'),
        'min_rate': request.args.get('min_rate'),
        'max_rate': request.args.get('max_rate'),
        'sort_by': request.args.get('sort_by', 'rate_asc'),
        'page': request.args.get('page', 1, type=int),
        'limit': request.args.get('limit', 20, type=int)
    }

    if getattr(g, 'current_user', None):
        user = g.current_user
        if filters.get('keyword'):
            log_user_activity(user['role'], user['user_id'], 'SEARCH_POLICY', f"Searched catalog for query: '{filters['keyword']}'")

    success, results, status_code = search_policies(filters)
    if not success:
        return api_response(success=False, message="Search failed.", error=results, status_code=status_code)

    return api_response(
        success=True,
        data=results,
        message=f"Found {results['pagination']['total']} matching policies.",
        status_code=200
    )


@policy_bp.route('/banks', methods=['GET'])
def get_public_banks():
    """Public endpoint to retrieve partner commercial banks for search filtering."""
    from services.admin_service import get_banks_directory
    success, banks, status_code = get_banks_directory()
    if not success:
        return api_response(success=False, message=banks, error="RETRIEVAL_ERROR", status_code=status_code)
    return api_response(success=True, data=banks, message="Banks loaded.", status_code=200)


@policy_bp.route('/<int:policy_id>', methods=['GET'])
@optional_token
def get_policy_specification(policy_id: int):
    """Public endpoint to view comprehensive policy specifications, terms, and verified reviews."""
    success, result, status_code = get_policy_by_id(policy_id)
    if not success:
        return api_response(success=False, message=result, error="POLICY_NOT_FOUND", status_code=status_code)

    if getattr(g, 'current_user', None):
        user = g.current_user
        log_user_activity(user['role'], user['user_id'], 'VIEW_POLICY', f"Inspected policy details: {result.get('policy_name')}")

    return api_response(
        success=True,
        data=result,
        message="Policy specifications retrieved successfully.",
        status_code=200
    )


@policy_bp.route('', methods=['POST'])
@token_required
@roles_allowed('employee', 'admin')
def create_new_policy():
    """Create a new banking policy (enforces bank isolation for bank employees)."""
    data = request.get_json(silent=True) or {}
    user = g.current_user
    user_role = user['role']
    user_id = user['user_id']
    user_bank_id = None

    if user_role == 'employee':
        user_bank_id = _get_employee_bank_id(user_id)
        if not user_bank_id:
            return api_response(success=False, message="Employee account is not bound to a bank.", status_code=403)

    success, result, status_code = create_policy(data, user_role, user_bank_id, user_id)
    if not success:
        return api_response(success=False, message=result, error="POLICY_CREATION_FAILED", status_code=status_code)

    return api_response(
        success=True,
        data=result,
        message="Banking policy registered successfully.",
        status_code=201
    )


@policy_bp.route('/<int:policy_id>', methods=['PUT'])
@token_required
@roles_allowed('employee', 'admin')
def update_existing_policy(policy_id: int):
    """Modify policy specifications (enforces institutional boundaries for bank employees)."""
    data = request.get_json(silent=True) or {}
    user = g.current_user
    user_role = user['role']
    user_id = user['user_id']
    user_bank_id = None

    if user_role == 'employee':
        user_bank_id = _get_employee_bank_id(user_id)

    success, result, status_code = update_policy(policy_id, data, user_role, user_bank_id, user_id)
    if not success:
        return api_response(success=False, message=result, error="POLICY_UPDATE_FAILED", status_code=status_code)

    return api_response(
        success=True,
        data=result,
        message="Banking policy updated successfully.",
        status_code=200
    )


@policy_bp.route('/<int:policy_id>', methods=['DELETE'])
@token_required
@roles_allowed('employee', 'admin')
def delete_existing_policy(policy_id: int):
    """Archive / soft-delete a policy."""
    user = g.current_user
    user_role = user['role']
    user_id = user['user_id']
    user_bank_id = None

    if user_role == 'employee':
        user_bank_id = _get_employee_bank_id(user_id)

    success, message, status_code = delete_policy(policy_id, user_role, user_bank_id, user_id)
    if not success:
        return api_response(success=False, message=message, error="DELETE_FAILED", status_code=status_code)

    return api_response(
        success=True,
        message=message,
        status_code=200
    )


@policy_bp.route('/<int:policy_id>/select', methods=['POST'])
@token_required
@roles_allowed('client')
def select_policy_canonical(policy_id: int):
    """
    Canonical client endpoint to select / take a policy.
    Body: { "client_notes": optional str }
    """
    client_id = g.current_user['user_id']
    data = request.get_json(silent=True) or {}
    client_notes = data.get('client_notes', 'Selected via policy catalog.')

    success, result, status_code = enroll_client_in_policy(client_id, policy_id, client_notes)
    if not success:
        return api_response(success=False, message=result, error="SELECTION_FAILED", status_code=status_code)

    return api_response(
        success=True,
        data=result,
        message="Policy successfully added to your enrolled portfolio.",
        status_code=201
    )
