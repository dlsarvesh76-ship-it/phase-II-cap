"""
Policy Selection & Comparison Routes Blueprint.
Exposes RESTful endpoints for Enrolled Portfolio Management,
Comparative Matrix Analysis, and Personalized Suggestions.
Base URL: /api/selections
"""
from flask import Blueprint, request, g
from middleware.auth_middleware import token_required
from middleware.role_middleware import roles_allowed
from services.selection_service import (
    enroll_client_in_policy,
    get_client_selections,
    unenroll_client_policy,
    compare_policy_catalog
)
from services.recommendation_service import get_client_recommendations
from utils.response import api_response

selection_bp = Blueprint('selection_bp', __name__)


@selection_bp.route('', methods=['POST'])
@token_required
@roles_allowed('client')
def record_selection():
    """
    Record that an authenticated client has enrolled in a policy.
    Expects: { policy_id: int, client_notes: optional str }
    """
    client_id = g.current_user['user_id']
    data = request.get_json(silent=True) or {}
    policy_id = data.get('policy_id')
    client_notes = data.get('client_notes', '')

    success, result, status_code = enroll_client_in_policy(client_id, policy_id, client_notes)
    if not success:
        return api_response(success=False, message=result, error="SELECTION_FAILED", status_code=status_code)

    return api_response(
        success=True,
        data=result,
        message="Policy successfully added to your enrolled portfolio.",
        status_code=status_code
    )


@selection_bp.route('/my-policies', methods=['GET'])
@token_required
@roles_allowed('client')
def get_my_enrolled_policies():
    """Retrieve full portfolio of policies taken by the client."""
    client_id = g.current_user['user_id']
    success, policies, status_code = get_client_selections(client_id)
    if not success:
        return api_response(success=False, message=policies, error="RETRIEVAL_FAILED", status_code=status_code)

    return api_response(
        success=True,
        data=policies,
        message="Enrolled policies portfolio loaded.",
        status_code=status_code
    )


@selection_bp.route('/<int:selection_id>', methods=['DELETE'])
@token_required
@roles_allowed('client')
def unenroll_policy(selection_id: int):
    """Remove a policy enrollment from client's recorded portfolio."""
    client_id = g.current_user['user_id']
    success, message, status_code = unenroll_client_policy(client_id, selection_id)
    if not success:
        return api_response(success=False, message=message, error="UNENROLL_FAILED", status_code=status_code)

    return api_response(success=True, message=message, status_code=status_code)


@selection_bp.route('/compare', methods=['POST'])
def compare_policies():
    """
    Public/Client endpoint to compare 2 to 4 policies side-by-side.
    Expects: { policy_ids: [int, int, ...] }
    """
    data = request.get_json(silent=True) or {}
    policy_ids = data.get('policy_ids') or []

    success, result, status_code = compare_policy_catalog(policy_ids)
    if not success:
        return api_response(success=False, message=result, error="COMPARISON_FAILED", status_code=status_code)

    return api_response(
        success=True,
        data=result,
        message=f"Comparative matrix generated for {len(result)} policies.",
        status_code=status_code
    )


@selection_bp.route('/recommendations', methods=['GET'])
@token_required
@roles_allowed('client')
def get_recommendations():
    """Retrieve personalized policy recommendations matching client profile."""
    client_id = g.current_user['user_id']
    success, result, status_code = get_client_recommendations(client_id)
    if not success:
        return api_response(success=False, message=result, error="RECOMMENDATION_ERROR", status_code=status_code)

    return api_response(
        success=True,
        data=result,
        message="Personalized recommendations calculated.",
        status_code=status_code
    )
