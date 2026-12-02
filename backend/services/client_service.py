"""
Client Domain Service.
Handles Client Dashboard metrics compilation, profile retrieval, profile updates,
and client-specific policy portfolios and activities.
"""
from database.db_connection import get_db_cursor
from database.db_queries import (
    FIND_CLIENT_BY_ID,
    UPDATE_CLIENT_PROFILE,
    GET_CLIENT_STATS,
    GET_CLIENT_RECENT_SELECTIONS,
    GET_RECOMMENDED_POLICIES_PREVIEW,
    GET_CLIENT_ACTIVITIES,
    GET_CLIENT_ENROLLED_POLICIES
)
from models.client_model import Client
from services.activity_service import log_user_activity
from utils.validators import sanitize_text, validate_phone

def get_client_dashboard_data(client_id: int) -> tuple[bool, dict | str, int]:
    """
    Retrieve personalized client dashboard data:
    - Welcome details & Profile summary
    - Summary metrics (Selected policies, Available policies, Reviews, Ratings)
    - Active enrolled policies list
    - Recommended policies preview
    - Recent client activity feed
    """
    try:
        with get_db_cursor(commit=False) as cursor:
            # 1. Client profile summary
            cursor.execute(FIND_CLIENT_BY_ID, (client_id,))
            client_row = cursor.fetchone()
            if not client_row:
                return False, "Client profile not found.", 404
            client = Client.from_dict(client_row).to_dict()

            # 2. Stats
            cursor.execute(GET_CLIENT_STATS, (client_id, client_id, client_id))
            stats = cursor.fetchone() or {
                "total_selected_policies": 0,
                "total_available_policies": 0,
                "total_reviews_written": 0,
                "total_ratings_given": 0
            }

            # 3. Recent policy selections
            cursor.execute(GET_CLIENT_RECENT_SELECTIONS, (client_id,))
            recent_selections = cursor.fetchall()

            # 4. Recommended policies preview
            cursor.execute(GET_RECOMMENDED_POLICIES_PREVIEW)
            recommended_preview = cursor.fetchall()

            # 5. Recent activities
            cursor.execute(GET_CLIENT_ACTIVITIES, (client_id, 6))
            recent_activities = cursor.fetchall()

        dashboard_data = {
            "client": client,
            "stats": stats,
            "recent_selections": recent_selections,
            "recommended_preview": recommended_preview,
            "recent_activities": recent_activities
        }

        return True, dashboard_data, 200

    except Exception as e:
        return False, f"Could not load client dashboard: {str(e)}", 500


def get_client_profile_by_id(client_id: int) -> tuple[bool, dict | str, int]:
    """Retrieve full authenticated client profile."""
    try:
        with get_db_cursor(commit=False) as cursor:
            cursor.execute(FIND_CLIENT_BY_ID, (client_id,))
            row = cursor.fetchone()
            if not row:
                return False, "Client profile not found.", 404
            client = Client.from_dict(row).to_dict()
            return True, client, 200
    except Exception as e:
        return False, f"Could not retrieve profile: {str(e)}", 500


def update_client_profile(client_id: int, data: dict) -> tuple[bool, dict | str, int]:
    """
    Update client profile details (full_name, phone, dob, occupation, annual_income, address).
    Validates phone and numeric inputs.
    """
    full_name = sanitize_text(data.get('full_name', ''))
    phone = sanitize_text(data.get('phone', ''))
    dob = data.get('date_of_birth')
    occupation = sanitize_text(data.get('occupation', 'Salaried Professional'))
    annual_income = data.get('annual_income', 0.0)
    address = sanitize_text(data.get('address', ''))

    if not full_name:
        return False, "Full name cannot be empty.", 400
    if not validate_phone(phone):
        return False, "Invalid phone number. Please enter a valid 10-digit Indian phone number.", 400

    try:
        annual_income = float(annual_income)
        if annual_income < 0:
            return False, "Annual income cannot be negative.", 400
    except (ValueError, TypeError):
        annual_income = 0.0

    try:
        with get_db_cursor(commit=True) as cursor:
            cursor.execute(
                UPDATE_CLIENT_PROFILE,
                (full_name, phone, dob, occupation, annual_income, address, client_id)
            )

        log_user_activity('client', client_id, 'PROFILE_UPDATE', f"Client updated personal profile details.")

        updated_client = {
            "client_id": client_id,
            "full_name": full_name,
            "phone": phone,
            "date_of_birth": str(dob) if dob else None,
            "occupation": occupation,
            "annual_income": annual_income,
            "address": address
        }

        return True, updated_client, 200

    except Exception as e:
        return False, f"Failed to update profile: {str(e)}", 500


def get_client_enrolled_portfolio(client_id: int) -> tuple[bool, list | str, int]:
    """Retrieve full portfolio of policies taken/enrolled by the client."""
    try:
        with get_db_cursor(commit=False) as cursor:
            cursor.execute(GET_CLIENT_ENROLLED_POLICIES, (client_id,))
            policies = cursor.fetchall()
        return True, policies, 200
    except Exception as e:
        return False, f"Failed to load enrolled policies: {str(e)}", 500


def get_client_activity_feed(client_id: int, limit: int = 20) -> tuple[bool, list | str, int]:
    """Retrieve caller's recent activity stream."""
    try:
        limit = min(100, max(1, limit))
        with get_db_cursor(commit=False) as cursor:
            cursor.execute(GET_CLIENT_ACTIVITIES, (client_id, limit))
            activities = cursor.fetchall()
        return True, activities, 200
    except Exception as e:
        return False, f"Could not load activities: {str(e)}", 500
