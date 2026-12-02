"""
Review Routes Blueprint.
Exposes RESTful endpoints for submitting policy reviews, viewing approved reviews,
client personal review feeds, and administrator moderation.
Base URL: /api/reviews
"""
from flask import Blueprint, request, g
from middleware.auth_middleware import token_required
from middleware.role_middleware import roles_allowed
from services.review_service import (
    submit_client_review,
    get_policy_reviews_feed,
    get_reviews_by_client,
    get_admin_reviews_catalog,
    update_moderation_status
)
from utils.response import api_response

review_bp = Blueprint('review_bp', __name__)


@review_bp.route('', methods=['POST'])
@token_required
@roles_allowed('client')
def submit_review():
    """
    Client endpoint to submit qualitative feedback and an optional star rating.
    Expects: { policy_id: int, review_title: str, review_text: str, score: optional int 1-5 }
    """
    client_id = g.current_user['user_id']
    data = request.get_json(silent=True) or {}
    policy_id = data.get('policy_id')
    review_text = (data.get('review_text') or data.get('comments') or '').strip()
    review_title = (data.get('review_title') or '').strip()
    if not review_title and review_text:
        review_title = (review_text[:40] + '...') if len(review_text) > 40 else review_text
    elif not review_title:
        review_title = 'Client Feedback'
    score = data.get('score') if data.get('score') is not None else data.get('rating_score')

    success, result, status_code = submit_client_review(
        client_id=client_id,
        policy_id=policy_id,
        review_title=review_title,
        review_text=review_text,
        score=score
    )
    if not success:
        return api_response(success=False, message=result, error="SUBMISSION_FAILED", status_code=status_code)

    return api_response(
        success=True,
        data=result,
        message="Your review has been published successfully.",
        status_code=status_code
    )


@review_bp.route('/policy/<int:policy_id>', methods=['GET'])
def get_policy_reviews(policy_id: int):
    """Public endpoint to fetch all approved reviews for a given banking policy."""
    success, reviews, status_code = get_policy_reviews_feed(policy_id)
    if not success:
        return api_response(success=False, message=reviews, error="RETRIEVAL_FAILED", status_code=status_code)

    return api_response(
        success=True,
        data=reviews,
        message=f"Retrieved {len(reviews)} reviews.",
        status_code=status_code
    )


@review_bp.route('/my', methods=['GET'])
@token_required
@roles_allowed('client')
def get_my_reviews():
    """Retrieve all reviews authored by the authenticated client."""
    client_id = g.current_user['user_id']
    success, reviews, status_code = get_reviews_by_client(client_id)
    if not success:
        return api_response(success=False, message=reviews, error="RETRIEVAL_FAILED", status_code=status_code)

    return api_response(
        success=True,
        data=reviews,
        message="Your reviews loaded successfully.",
        status_code=status_code
    )


@review_bp.route('/admin', methods=['GET'])
@token_required
@roles_allowed('admin')
def get_admin_reviews():
    """Administrator endpoint to view all reviews across the platform for moderation."""
    success, reviews, status_code = get_admin_reviews_catalog()
    if not success:
        return api_response(success=False, message=reviews, error="RETRIEVAL_FAILED", status_code=status_code)

    return api_response(
        success=True,
        data=reviews,
        message="Review moderation catalog retrieved.",
        status_code=status_code
    )


@review_bp.route('/<int:review_id>/status', methods=['PUT'])
@token_required
@roles_allowed('admin')
def moderate_review(review_id: int):
    """Administrator endpoint to approve or flag a review."""
    data = request.get_json(silent=True) or {}
    new_status = data.get('status')
    admin_id = g.current_user['user_id']

    success, message, status_code = update_moderation_status(review_id, new_status, admin_id)
    if not success:
        return api_response(success=False, message=message, error="MODERATION_FAILED", status_code=status_code)

    return api_response(success=True, message=message, status_code=status_code)
