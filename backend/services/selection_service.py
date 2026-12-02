"""
Policy Selection & Comparison Service.
Handles client policy enrollments with policy existence checks,
portfolio management, and side-by-side comparative matrix evaluations.
"""
from database.db_connection import get_db_cursor
from database.db_queries import (
    CHECK_POLICY_EXISTS_AND_ACTIVE,
    INSERT_POLICY_SELECTION,
    GET_CLIENT_ENROLLED_POLICIES,
    DELETE_POLICY_SELECTION
)
from models.selection_model import PolicySelection
from services.activity_service import log_user_activity
from utils.validators import sanitize_text


def enroll_client_in_policy(client_id: int, policy_id: int, client_notes: str = "") -> tuple[bool, dict | str, int]:
    """
    Record that an authenticated client has enrolled in a policy.
    Validates policy existence and active status before persisting.
    """
    if not policy_id:
        return False, "Policy ID is required.", 400

    clean_notes = sanitize_text(client_notes or 'Selected via portal.')

    try:
        with get_db_cursor(commit=False) as cursor:
            # 1. Validate policy existence and active status
            cursor.execute(CHECK_POLICY_EXISTS_AND_ACTIVE, (policy_id,))
            policy = cursor.fetchone()
            if not policy:
                return False, f"Policy #{policy_id} does not exist.", 404
            if policy.get('status') != 'active':
                return False, f"Policy '{policy.get('policy_name')}' is currently inactive.", 400

        # 2. Insert or update policy selection
        with get_db_cursor(commit=True) as cursor:
            cursor.execute(
                INSERT_POLICY_SELECTION,
                (client_id, policy_id, clean_notes)
            )
            selection_id = cursor.lastrowid

        log_user_activity('client', client_id, 'POLICY_SELECT', f"Client enrolled in Policy #{policy_id}: {policy.get('policy_name')}")

        selection_record = {
            "selection_id": selection_id,
            "client_id": client_id,
            "policy_id": policy_id,
            "policy_name": policy.get('policy_name'),
            "status": "active",
            "client_notes": clean_notes
        }
        return True, selection_record, 201

    except Exception as e:
        return False, f"Failed to record policy enrollment: {str(e)}", 500


def get_client_selections(client_id: int) -> tuple[bool, list | str, int]:
    """Retrieve full portfolio of enrolled policies for a client."""
    try:
        with get_db_cursor(commit=False) as cursor:
            cursor.execute(GET_CLIENT_ENROLLED_POLICIES, (client_id,))
            policies = cursor.fetchall()
        return True, policies, 200
    except Exception as e:
        return False, f"Failed to retrieve enrolled policies: {str(e)}", 500


def unenroll_client_policy(client_id: int, selection_id: int) -> tuple[bool, str, int]:
    """Remove a policy enrollment from client's portfolio."""
    try:
        with get_db_cursor(commit=True) as cursor:
            cursor.execute(DELETE_POLICY_SELECTION, (selection_id, client_id))
            affected = cursor.rowcount

        if affected == 0:
            return False, "Enrollment record not found or does not belong to your account.", 404

        log_user_activity('client', client_id, 'POLICY_UNENROLL', f"Client removed policy selection record #{selection_id}")
        return True, "Policy removed from your enrolled portfolio.", 200

    except Exception as e:
        return False, f"Could not remove policy selection: {str(e)}", 500


def compare_policy_catalog(policy_ids: list) -> tuple[bool, list | str, int]:
    """
    Generate comparative analysis across 2 to 4 banking policies.
    Validates policy IDs, count, and database existence.
    """
    if not isinstance(policy_ids, list):
        return False, "Policy IDs must be provided as a list of numbers.", 400

    # Extract distinct valid integer IDs
    clean_ids = list(dict.fromkeys([int(i) for i in policy_ids if str(i).isdigit()]))

    if len(clean_ids) < 2:
        return False, "Please select at least 2 distinct policies to compare.", 400

    if len(clean_ids) > 4:
        return False, "A maximum of 4 policies can be compared at a time.", 400

    format_strings = ','.join(['%s'] * len(clean_ids))
    query = f"""
        SELECT p.policy_id, p.bank_id, p.policy_name, p.policy_code, p.policy_type,
               p.description, p.benefits, p.eligibility, p.terms_conditions,
               p.min_investment, p.max_investment, p.interest_rate, p.tenure_months,
               b.bank_name, b.bank_code, b.logo_url,
               COALESCE(ROUND(AVG(r.score), 1), 0.0) AS average_rating,
               COUNT(DISTINCT r.rating_id) AS total_ratings
        FROM policies p
        JOIN banks b ON p.bank_id = b.bank_id
        LEFT JOIN ratings r ON p.policy_id = r.policy_id
        WHERE p.policy_id IN ({format_strings}) AND p.status = 'active'
        GROUP BY p.policy_id, b.bank_id;
    """

    try:
        with get_db_cursor(commit=False) as cursor:
            cursor.execute(query, tuple(clean_ids))
            policies = cursor.fetchall()

        if len(policies) < len(clean_ids):
            found_ids = {p['policy_id'] for p in policies}
            missing_ids = [str(pid) for pid in clean_ids if pid not in found_ids]
            # Informative message if some IDs were not found
            if not policies:
                return False, f"None of the specified policies were found: {', '.join(missing_ids)}", 404

        return True, policies, 200

    except Exception as e:
        return False, f"Failed to generate comparison matrix: {str(e)}", 500
