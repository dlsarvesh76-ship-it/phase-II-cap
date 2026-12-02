"""
Rating Routes Blueprint.
Exposes RESTful endpoints for submitting star ratings and viewing statistical rating distributions.
Base URL: /api/ratings
"""
from flask import Blueprint, request, g
from middleware.auth_middleware import token_required
from middleware.role_middleware import roles_allowed
from services.rating_service import submit_policy_rating, get_policy_rating_summary
from utils.response import api_response

rating_bp = Blueprint('rating_bp', __name__)


@rating_bp.route('', methods=['POST'])
@token_required
@roles_allowed('client')
def submit_rating():
    """
    Client endpoint to submit or update a numerical rating (1 to 5 stars) for a policy.
    Expects: { policy_id: int, score: int }
    """
    client_id = g.current_user['user_id']
    data = request.get_json(silent=True) or {}
    policy_id = data.get('policy_id')
    score = data.get('score') if data.get('score') is not None else data.get('rating_score', 5)

    success, result, status_code = submit_policy_rating(client_id, policy_id, score)
    if not success:
        return api_response(success=False, message=result, error="RATING_FAILED", status_code=status_code)

    return api_response(
        success=True,
        data=result,
        message=f"Thank you! Your {result['score']}-star rating has been recorded.",
        status_code=status_code
    )


@rating_bp.route('/<int:policy_id>', methods=['GET'])
def get_policy_ratings(policy_id: int):
    """Public endpoint to fetch rating statistics and star distribution for a given policy."""
    success, summary, status_code = get_policy_rating_summary(policy_id)
    if not success:
        return api_response(success=False, message=summary, error="RETRIEVAL_FAILED", status_code=status_code)

    return api_response(
        success=True,
        data=summary,
        message="Rating breakdown retrieved.",
        status_code=status_code
    )
