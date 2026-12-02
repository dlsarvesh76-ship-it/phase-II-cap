"""
Activity Logging Service.
Records immutable audit logs of user actions into the user_activities MySQL table
and provides audit trail retrieval and filtration for administrators and users.
"""
from flask import has_request_context
from database.db_connection import get_db_cursor
from database.db_queries import (
    INSERT_USER_ACTIVITY,
    GET_MY_ACTIVITIES,
    GET_DISTINCT_ACTION_TYPES
)
from models.activity_model import UserActivity
from utils.helpers import get_client_ip, get_user_agent
from utils.logger import logger


def log_user_activity(user_type: str, user_id: int | None, action_type: str, description: str):
    """
    Log an event into user_activities.
    Fails safely without raising exceptions to protect primary request transactions.
    """
    try:
        if has_request_context():
            ip = get_client_ip()
            agent = get_user_agent()
        else:
            ip = "127.0.0.1"
            agent = "System-Internal/Test"

        with get_db_cursor(commit=True) as cursor:
            cursor.execute(
                INSERT_USER_ACTIVITY,
                (user_type, user_id, action_type, description, ip, agent)
            )
    except Exception as e:
        logger.warning(f"Could not record activity log: {e}")


def get_filtered_system_activities(filters: dict) -> tuple[bool, dict | str, int]:
    """Retrieve global immutable audit logs with pagination and filters."""
    page = max(1, int(filters.get('page', 1) or 1))
    limit = min(100, max(5, int(filters.get('limit', 25) or 25)))
    offset = (page - 1) * limit

    user_type_filter = (filters.get('user_type') or '').strip()
    action_type_filter = (filters.get('action_type') or '').strip()
    search = (filters.get('search') or '').strip()

    try:
        with get_db_cursor(commit=False) as cursor:
            conditions = []
            params = []

            if user_type_filter:
                conditions.append("ua.user_type = %s")
                params.append(user_type_filter)
            if action_type_filter:
                conditions.append("ua.action_type = %s")
                params.append(action_type_filter)
            if search:
                conditions.append("(ua.description LIKE %s OR ua.ip_address LIKE %s)")
                params.extend([f"%{search}%", f"%{search}%"])

            where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""

            query = f"""
                SELECT ua.activity_id, ua.user_type, ua.user_id, ua.action_type, ua.description,
                       ua.ip_address, ua.user_agent, ua.created_at,
                       CASE 
                           WHEN ua.user_type = 'client' THEN COALESCE(c.full_name, c.email, 'Client')
                           WHEN ua.user_type = 'employee' THEN COALESCE(e.full_name, e.email, 'Bank Employee')
                           WHEN ua.user_type = 'admin' THEN COALESCE(a.full_name, a.email, 'Administrator')
                           ELSE 'System/Guest'
                       END AS user_display_name
                FROM user_activities ua
                LEFT JOIN clients c ON ua.user_id = c.client_id AND ua.user_type = 'client'
                LEFT JOIN employees e ON ua.user_id = e.employee_id AND ua.user_type = 'employee'
                LEFT JOIN admins a ON ua.user_id = a.admin_id AND ua.user_type = 'admin'
                {where_clause}
                ORDER BY ua.created_at DESC
                LIMIT %s OFFSET %s;
            """
            exec_params = list(params) + [limit, offset]
            cursor.execute(query, exec_params)
            rows = cursor.fetchall()

            count_query = f"SELECT COUNT(*) AS total FROM user_activities ua {where_clause};"
            cursor.execute(count_query, params)
            total_count = cursor.fetchone()['total']

            activities = [UserActivity.from_dict(row).to_dict() for row in rows]

        payload = {
            "activities": activities,
            "pagination": {
                "total": total_count,
                "page": page,
                "limit": limit,
                "total_pages": (total_count + limit - 1) // limit if total_count > 0 else 1
            }
        }
        return True, payload, 200

    except Exception as e:
        return False, f"Could not fetch system activities: {str(e)}", 500


def get_caller_activities(user_type: str, user_id: int, limit: int = 20) -> tuple[bool, list | str, int]:
    """Retrieve personal activities for the authenticated user."""
    try:
        limit = min(100, max(1, limit))
        with get_db_cursor(commit=False) as cursor:
            cursor.execute(GET_MY_ACTIVITIES, (user_type, user_id, limit))
            activities = cursor.fetchall()
        return True, activities, 200
    except Exception as e:
        return False, f"Could not load personal activities: {str(e)}", 500


def get_distinct_action_types_list() -> tuple[bool, list | str, int]:
    """Retrieve distinct action types recorded in user activities for UI filter dropdowns."""
    try:
        with get_db_cursor(commit=False) as cursor:
            cursor.execute(GET_DISTINCT_ACTION_TYPES)
            rows = cursor.fetchall()
            action_types = [r['action_type'] for r in rows if r.get('action_type')]
        return True, action_types, 200
    except Exception as e:
        return False, f"Could not load action types: {str(e)}", 500
