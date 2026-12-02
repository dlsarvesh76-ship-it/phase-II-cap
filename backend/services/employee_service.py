"""
Employee Domain Service.
Encapsulates bank employee dashboard analytics, institutional tenancy isolation,
bank-specific catalog CRUD, and institutional activity tracking.
"""
from database.db_connection import get_db_cursor
from database.db_queries import (
    GET_EMPLOYEE_DASHBOARD_STATS,
    GET_BANK_POLICIES,
    GET_BANK_CLIENT_ACTIVITIES
)
from models.employee_model import Employee
from models.policy_model import Policy
from services.activity_service import log_user_activity


def get_employee_by_id(employee_id: int) -> Employee | None:
    """Retrieve employee details and associated bank institution."""
    try:
        with get_db_cursor(commit=False) as cursor:
            cursor.execute(
                """
                SELECT e.employee_id, e.bank_id, e.employee_code, e.full_name, e.email, e.phone,
                       e.department, e.status, b.bank_name, b.bank_code
                FROM employees e
                JOIN banks b ON e.bank_id = b.bank_id
                WHERE e.employee_id = %s;
                """,
                (employee_id,)
            )
            row = cursor.fetchone()
            return Employee.from_dict(row) if row else None
    except Exception:
        return None


def get_employee_dashboard_data(employee_id: int) -> tuple[bool, dict | str, int]:
    """Retrieve operational dashboard data for a bank employee."""
    try:
        employee = get_employee_by_id(employee_id)
        if not employee:
            return False, "Employee profile not found.", 404

        bank_id = employee.bank_id

        with get_db_cursor(commit=False) as cursor:
            # 1. Operational stats
            cursor.execute(GET_EMPLOYEE_DASHBOARD_STATS, (bank_id, bank_id, bank_id, bank_id))
            stats = cursor.fetchone() or {
                "total_bank_policies": 0,
                "active_bank_policies": 0,
                "enrolled_clients_count": 0,
                "average_policy_rating": 0.0
            }

            # 2. Bank policies inventory
            cursor.execute(GET_BANK_POLICIES, (bank_id,))
            policies = cursor.fetchall()

            # 3. Client activity for this bank
            bank_keyword = f"%{employee.bank_name}%"
            cursor.execute(GET_BANK_CLIENT_ACTIVITIES, (bank_keyword, 10))
            client_activities = cursor.fetchall()

        payload = {
            "employee": employee.to_dict(),
            "stats": stats,
            "policies": policies,
            "client_activities": client_activities
        }
        return True, payload, 200

    except Exception as e:
        return False, f"Failed to load employee dashboard: {str(e)}", 500


def get_employee_policies(employee_id: int) -> tuple[bool, list | str, int]:
    """List all policies managed by the employee's bank."""
    try:
        employee = get_employee_by_id(employee_id)
        if not employee:
            return False, "Employee not found.", 404

        with get_db_cursor(commit=False) as cursor:
            cursor.execute(GET_BANK_POLICIES, (employee.bank_id,))
            policies = cursor.fetchall()

        return True, policies, 200
    except Exception as e:
        return False, f"Could not retrieve policies: {str(e)}", 500


def get_employee_activity_stream(employee_id: int, limit: int = 50) -> tuple[bool, list | str, int]:
    """Retrieve client actions on the employee's bank policies."""
    try:
        employee = get_employee_by_id(employee_id)
        if not employee:
            return False, "Employee not found.", 404

        limit = min(100, max(1, limit))
        bank_keyword = f"%{employee.bank_name}%"
        with get_db_cursor(commit=False) as cursor:
            cursor.execute(GET_BANK_CLIENT_ACTIVITIES, (bank_keyword, limit))
            activities = cursor.fetchall()

        return True, activities, 200
    except Exception as e:
        return False, f"Could not load bank activity: {str(e)}", 500


def create_employee_policy(employee_id: int, data: dict) -> tuple[bool, dict | str, int]:
    """Create a new policy strictly bound to the employee's affiliated bank."""
    employee = get_employee_by_id(employee_id)
    if not employee or not employee.bank_id:
        return False, "Employee account is not bound to an active bank.", 403

    data['bank_id'] = employee.bank_id
    policy_obj = Policy.from_dict(data)
    is_valid, msg = policy_obj.validate()
    if not is_valid:
        return False, msg, 400

    try:
        with get_db_cursor(commit=False) as cursor:
            cursor.execute("SELECT policy_id FROM policies WHERE policy_code = %s;", (policy_obj.policy_code,))
            if cursor.fetchone():
                return False, f"A policy with code '{policy_obj.policy_code}' already exists.", 409

        insert_sql = """
            INSERT INTO policies (
                bank_id, policy_name, policy_code, policy_type, description,
                benefits, eligibility, terms_conditions, min_investment, max_investment,
                interest_rate, tenure_months, status
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s);
        """
        with get_db_cursor(commit=True) as cursor:
            cursor.execute(
                insert_sql,
                (
                    policy_obj.bank_id, policy_obj.policy_name, policy_obj.policy_code, policy_obj.policy_type,
                    policy_obj.description, policy_obj.benefits, policy_obj.eligibility, policy_obj.terms_conditions,
                    policy_obj.min_investment, policy_obj.max_investment, policy_obj.interest_rate,
                    policy_obj.tenure_months, policy_obj.status
                )
            )
            policy_obj.policy_id = cursor.lastrowid

        log_user_activity('employee', employee_id, 'POLICY_CREATE', f"Employee created policy: {policy_obj.policy_name} ({policy_obj.policy_code})")
        return True, policy_obj.to_dict(), 201

    except Exception as e:
        return False, f"Failed to persist policy: {str(e)}", 500


def update_employee_policy(employee_id: int, policy_id: int, data: dict) -> tuple[bool, dict | str, int]:
    """Update a policy record with institutional boundary enforcement."""
    employee = get_employee_by_id(employee_id)
    if not employee or not employee.bank_id:
        return False, "Employee account is not bound to an active bank.", 403

    try:
        with get_db_cursor(commit=False) as cursor:
            cursor.execute("SELECT policy_id, bank_id, policy_name, policy_code FROM policies WHERE policy_id = %s;", (policy_id,))
            existing = cursor.fetchone()
            if not existing:
                return False, "Target policy does not exist.", 404

            if existing['bank_id'] != employee.bank_id:
                return False, "Unauthorized. You cannot modify policies belonging to other banks.", 403

        policy_obj = Policy.from_dict(data)
        policy_obj.policy_id = policy_id
        policy_obj.bank_id = employee.bank_id
        is_valid, msg = policy_obj.validate()
        if not is_valid:
            return False, msg, 400

        update_sql = """
            UPDATE policies
            SET policy_name = %s, policy_type = %s, description = %s, benefits = %s,
                eligibility = %s, terms_conditions = %s, min_investment = %s, max_investment = %s,
                interest_rate = %s, tenure_months = %s, status = %s
            WHERE policy_id = %s AND bank_id = %s;
        """
        with get_db_cursor(commit=True) as cursor:
            cursor.execute(
                update_sql,
                (
                    policy_obj.policy_name, policy_obj.policy_type, policy_obj.description, policy_obj.benefits,
                    policy_obj.eligibility, policy_obj.terms_conditions, policy_obj.min_investment,
                    policy_obj.max_investment, policy_obj.interest_rate, policy_obj.tenure_months,
                    policy_obj.status, policy_id, employee.bank_id
                )
            )

        log_user_activity('employee', employee_id, 'POLICY_UPDATE', f"Employee modified policy #{policy_id}: {policy_obj.policy_name}")
        return True, policy_obj.to_dict(), 200

    except Exception as e:
        return False, f"Failed to update policy: {str(e)}", 500


def delete_employee_policy(employee_id: int, policy_id: int) -> tuple[bool, str, int]:
    """Archive/delete a policy with institutional boundary verification."""
    employee = get_employee_by_id(employee_id)
    if not employee or not employee.bank_id:
        return False, "Employee account is not bound to an active bank.", 403

    try:
        with get_db_cursor(commit=False) as cursor:
            cursor.execute("SELECT policy_id, bank_id, policy_name FROM policies WHERE policy_id = %s;", (policy_id,))
            existing = cursor.fetchone()
            if not existing:
                return False, "Policy not found.", 404

            if existing['bank_id'] != employee.bank_id:
                return False, "Access denied. Cannot archive another bank's policy.", 403

        with get_db_cursor(commit=True) as cursor:
            cursor.execute("UPDATE policies SET status = 'archived' WHERE policy_id = %s AND bank_id = %s;", (policy_id, employee.bank_id))

        log_user_activity('employee', employee_id, 'POLICY_ARCHIVE', f"Employee archived policy #{policy_id}: {existing['policy_name']}")
        return True, "Policy archived successfully.", 200

    except Exception as e:
        return False, f"Failed to archive policy: {str(e)}", 500


def get_bank_policy_analytics(employee_id: int) -> tuple[bool, list | str, int]:
    """Retrieve per-policy analytics for the employee's bank."""
    employee = get_employee_by_id(employee_id)
    if not employee:
        return False, "Employee not found.", 404

    try:
        with get_db_cursor(commit=False) as cursor:
            cursor.execute("""
                SELECT p.policy_id, p.policy_name, p.policy_type, p.interest_rate, p.tenure_months, p.status,
                       b.bank_name, b.bank_code,
                       COUNT(DISTINCT ps.selection_id) AS total_enrollments,
                       COUNT(DISTINCT r.rating_id) AS total_ratings,
                       COALESCE(ROUND(AVG(r.score), 1), 0.0) AS average_rating,
                       COUNT(DISTINCT rev.review_id) AS total_reviews
                FROM policies p
                JOIN banks b ON p.bank_id = b.bank_id
                LEFT JOIN policy_selections ps ON p.policy_id = ps.policy_id
                LEFT JOIN ratings r ON p.policy_id = r.policy_id
                LEFT JOIN reviews rev ON p.policy_id = rev.policy_id
                WHERE p.bank_id = %s
                GROUP BY p.policy_id, b.bank_id
                ORDER BY total_enrollments DESC, average_rating DESC;
            """, (employee.bank_id,))
            analytics = cursor.fetchall()
        return True, analytics, 200
    except Exception as e:
        return False, f"Failed to compile policy analytics: {str(e)}", 500
