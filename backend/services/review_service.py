"""
Review Domain Service.
Handles qualitative review submissions, policy existence validation,
feed retrieval, and administrator review moderation workflows.
"""
from database.db_connection import get_db_cursor
from database.db_queries import (
    CHECK_POLICY_EXISTS_AND_ACTIVE,
    INSERT_REVIEW,
    GET_APPROVED_REVIEWS_FOR_POLICY,
    GET_CLIENT_REVIEWS,
    GET_ALL_REVIEWS_FOR_ADMIN,
    UPDATE_REVIEW_STATUS,
    UPSERT_RATING
)
from models.review_model import Review
from services.activity_service import log_user_activity
from utils.validators import sanitize_text


def submit_client_review(
    client_id: int,
    policy_id: int,
    review_title: str,
    review_text: str,
    score: int | None = None
) -> tuple[bool, dict | str, int]:
    """
    Client endpoint to submit qualitative feedback and an optional star rating.
    Validates policy existence and content requirements.
    """
    if not policy_id:
        return False, "Policy ID is required.", 400

    clean_title = sanitize_text(review_title or '', max_length=200)
    clean_text = sanitize_text(review_text or '', max_length=3000)

    review_obj = Review(
        client_id=client_id,
        policy_id=policy_id,
        review_title=clean_title,
        review_text=clean_text,
        status='approved'
    )
    is_valid, err_msg = review_obj.validate()
    if not is_valid:
        return False, err_msg, 400

    try:
        with get_db_cursor(commit=False) as cursor:
            # 1. Verify policy existence
            cursor.execute(CHECK_POLICY_EXISTS_AND_ACTIVE, (policy_id,))
            policy = cursor.fetchone()
            if not policy:
                return False, f"Policy #{policy_id} does not exist.", 404

        # 2. Insert review
        with get_db_cursor(commit=True) as cursor:
            cursor.execute(
                INSERT_REVIEW,
                (client_id, policy_id, review_obj.review_title, review_obj.review_text)
            )
            review_obj.review_id = cursor.lastrowid

            # 3. If numerical score also provided, upsert into ratings
            if score is not None:
                try:
                    score_int = int(score)
                    if 1 <= score_int <= 5:
                        cursor.execute(UPSERT_RATING, (client_id, policy_id, score_int))
                except (ValueError, TypeError):
                    pass

        log_user_activity(
            'client',
            client_id,
            'SUBMIT_REVIEW',
            f"Client posted review: '{review_obj.review_title}' for Policy #{policy_id}: {policy.get('policy_name')}"
        )

        return True, review_obj.to_dict(), 201

    except Exception as e:
        return False, f"Failed to submit review: {str(e)}", 500


def get_policy_reviews_feed(policy_id: int) -> tuple[bool, list | str, int]:
    """Fetch approved qualitative reviews for a specific policy."""
    try:
        with get_db_cursor(commit=False) as cursor:
            # Verify existence
            cursor.execute(CHECK_POLICY_EXISTS_AND_ACTIVE, (policy_id,))
            if not cursor.fetchone():
                return False, f"Policy #{policy_id} not found.", 404

            cursor.execute(GET_APPROVED_REVIEWS_FOR_POLICY, (policy_id,))
            reviews = cursor.fetchall()

        return True, reviews, 200
    except Exception as e:
        return False, f"Could not retrieve reviews: {str(e)}", 500


def get_reviews_by_client(client_id: int) -> tuple[bool, list | str, int]:
    """Retrieve all reviews authored by the authenticated client."""
    try:
        with get_db_cursor(commit=False) as cursor:
            cursor.execute(GET_CLIENT_REVIEWS, (client_id,))
            reviews = cursor.fetchall()
        return True, reviews, 200
    except Exception as e:
        return False, f"Failed to load your reviews: {str(e)}", 500


def get_admin_reviews_catalog() -> tuple[bool, list | str, int]:
    """Administrator endpoint to view all reviews across the platform for moderation."""
    try:
        with get_db_cursor(commit=False) as cursor:
            cursor.execute(GET_ALL_REVIEWS_FOR_ADMIN)
            reviews = cursor.fetchall()
        return True, reviews, 200
    except Exception as e:
        return False, f"Failed to load reviews for moderation: {str(e)}", 500


def update_moderation_status(review_id: int, new_status: str, admin_id: int) -> tuple[bool, str, int]:
    """Administrator endpoint to approve, pend, or flag a review."""
    if new_status not in ['approved', 'pending', 'flagged']:
        return False, "Invalid status. Must be 'approved', 'pending', or 'flagged'.", 400

    try:
        with get_db_cursor(commit=True) as cursor:
            cursor.execute(UPDATE_REVIEW_STATUS, (new_status, review_id))
            if cursor.rowcount == 0:
                return False, f"Review #{review_id} not found.", 404

        log_user_activity('admin', admin_id, 'MODERATE_REVIEW', f"Admin set Review #{review_id} status to '{new_status}'")
        return True, f"Review status updated to {new_status}.", 200

    except Exception as e:
        return False, f"Failed to update review status: {str(e)}", 500
