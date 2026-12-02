"""
Rating Domain Service.
Handles policy rating submissions (1-5 stars) with policy existence verification,
range enforcement, and statistical distribution compilation.
"""
from database.db_connection import get_db_cursor
from database.db_queries import (
    CHECK_POLICY_EXISTS_AND_ACTIVE,
    UPSERT_RATING,
    GET_POLICY_RATINGS_SUMMARY
)
from models.rating_model import Rating
from services.activity_service import log_user_activity


def submit_policy_rating(client_id: int, policy_id: int, score: int) -> tuple[bool, dict | str, int]:
    """
    Submit or update a numerical rating (1 to 5 stars) for a verified active policy.
    Validates range, malformed input, and policy existence.
    """
    if not policy_id:
        return False, "Policy ID is required.", 400

    try:
        score_val = int(score)
    except (ValueError, TypeError):
        return False, "Rating score must be an integer between 1 and 5.", 400

    rating_obj = Rating(client_id=client_id, policy_id=policy_id, score=score_val)
    is_valid, err_msg = rating_obj.validate()
    if not is_valid:
        return False, err_msg, 400

    try:
        with get_db_cursor(commit=False) as cursor:
            # Verify policy existence
            cursor.execute(CHECK_POLICY_EXISTS_AND_ACTIVE, (policy_id,))
            policy = cursor.fetchone()
            if not policy:
                return False, f"Policy #{policy_id} does not exist.", 404

        # Upsert rating into database
        with get_db_cursor(commit=True) as cursor:
            cursor.execute(UPSERT_RATING, (client_id, policy_id, rating_obj.score))

        log_user_activity(
            'client',
            client_id,
            'SUBMIT_RATING',
            f"Client submitted a {rating_obj.score}-star rating for Policy #{policy_id}: {policy.get('policy_name')}"
        )

        return True, rating_obj.to_dict(), 200

    except Exception as e:
        return False, f"Failed to record rating: {str(e)}", 500


def get_policy_rating_summary(policy_id: int) -> tuple[bool, dict | str, int]:
    """Retrieve rating statistics and star distribution breakdown for a policy."""
    try:
        with get_db_cursor(commit=False) as cursor:
            # Check existence
            cursor.execute(CHECK_POLICY_EXISTS_AND_ACTIVE, (policy_id,))
            if not cursor.fetchone():
                return False, f"Policy #{policy_id} not found.", 404

            cursor.execute(GET_POLICY_RATINGS_SUMMARY, (policy_id,))
            summary = cursor.fetchone() or {
                "average_score": 0.0,
                "total_ratings": 0,
                "five_stars": 0,
                "four_stars": 0,
                "three_stars": 0,
                "two_stars": 0,
                "one_star": 0
            }

        return True, summary, 200
    except Exception as e:
        return False, f"Could not retrieve ratings: {str(e)}", 500
