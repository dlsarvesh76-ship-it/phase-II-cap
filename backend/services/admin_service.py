"""
Administrator Domain Service.
Handles Platform Governance, User Lifecycle Management (Clients & Staff),
System Audit Auditing, KPI Aggregation, and Analytics.
"""
from database.db_connection import get_db_cursor
from database.db_queries import (
    GET_ADMIN_SYSTEM_METRICS,
    GET_ADMIN_SYSTEM_METRICS_DIRECT,
    GET_SYSTEM_ACTIVITIES,
    GET_ALL_CLIENTS,
    UPDATE_CLIENT_STATUS,
    GET_ALL_EMPLOYEES,
    INSERT_EMPLOYEE,
    UPDATE_EMPLOYEE_STATUS,
    GET_ALL_BANKS,
    GET_REPORT_BANK_BREAKDOWN,
    GET_REPORT_CATEGORY_BREAKDOWN
)
from utils.security import hash_password
from utils.validators import validate_email, sanitize_text
from utils.logger import logger
from services.activity_service import log_user_activity
import random


def get_admin_dashboard_data() -> tuple[bool, dict | str, int]:
    """Retrieve platform overview KPIs, recent clients, and recent system activities."""
    try:
        with get_db_cursor(commit=False) as cursor:
            # 1. System Metrics (Try view first, fallback to direct query if needed)
            try:
                cursor.execute(GET_ADMIN_SYSTEM_METRICS)
                metrics = cursor.fetchone() or {}
            except Exception:
                cursor.execute(GET_ADMIN_SYSTEM_METRICS_DIRECT)
                metrics = cursor.fetchone() or {}

            # 2. Recent Registered Clients
            cursor.execute("SELECT client_id, full_name, email, phone, status, created_at FROM clients ORDER BY created_at DESC LIMIT 5;")
            recent_clients = cursor.fetchall()

            # 3. Recent System Activities
            cursor.execute(GET_SYSTEM_ACTIVITIES, (8, 0))
            recent_activities = cursor.fetchall()

        dashboard_data = {
            "metrics": metrics,
            "recent_clients": recent_clients,
            "recent_activities": recent_activities
        }
        return True, dashboard_data, 200

    except Exception as e:
        return False, f"Failed to load admin dashboard: {str(e)}", 500


def get_admin_statistics() -> tuple[bool, dict | str, int]:
    """Retrieve exact statistical counts of clients, employees, policies, ratings, reviews, and recent activities."""
    try:
        with get_db_cursor(commit=False) as cursor:
            cursor.execute(GET_ADMIN_SYSTEM_METRICS_DIRECT)
            counts = cursor.fetchone() or {
                "total_clients": 0,
                "total_employees": 0,
                "total_policies": 0,
                "total_ratings": 0,
                "total_reviews": 0,
                "total_banks": 0
            }

            cursor.execute(GET_SYSTEM_ACTIVITIES, (5, 0))
            recent_activities = cursor.fetchall()

        stats = {
            "counts": counts,
            "recent_activities": recent_activities
        }
        return True, stats, 200

    except Exception as e:
        return False, f"Failed to retrieve statistics: {str(e)}", 500


def get_clients_directory() -> tuple[bool, list | str, int]:
    """Retrieve directory of all registered retail clients."""
    try:
        with get_db_cursor(commit=False) as cursor:
            cursor.execute(GET_ALL_CLIENTS)
            clients = cursor.fetchall()
        return True, clients, 200
    except Exception as e:
        return False, f"Failed to retrieve clients: {str(e)}", 500


def set_client_status(client_id: int, new_status: str, admin_id: int) -> tuple[bool, str, int]:
    """Update client status ('active' or 'suspended')."""
    if new_status not in ['active', 'suspended']:
        return False, "Invalid status. Must be 'active' or 'suspended'.", 400

    try:
        with get_db_cursor(commit=True) as cursor:
            cursor.execute(UPDATE_CLIENT_STATUS, (new_status, client_id))

        log_user_activity('admin', admin_id, 'CLIENT_STATUS_CHANGE', f"Admin set client #{client_id} status to '{new_status}'.")
        return True, f"Client status updated to {new_status}.", 200
    except Exception as e:
        return False, f"Failed to update client status: {str(e)}", 500


def get_employees_directory() -> tuple[bool, list | str, int]:
    """Retrieve directory of all bank staff across all institutions."""
    try:
        with get_db_cursor(commit=False) as cursor:
            cursor.execute(GET_ALL_EMPLOYEES)
            employees = cursor.fetchall()
        return True, employees, 200
    except Exception as e:
        return False, f"Failed to retrieve employees: {str(e)}", 500


def provision_new_employee(data: dict, admin_id: int) -> tuple[bool, dict | str, int]:
    """Provision a new bank staff account with secure hashing and duplicate checks."""
    bank_id = data.get('bank_id')
    code = sanitize_text(data.get('employee_code', '')).upper()
    if not code and bank_id:
        code = f"EMP-{bank_id}-{random.randint(1000, 9999)}"
    name = sanitize_text(data.get('full_name', ''))
    email = sanitize_text(data.get('email', '')).lower()
    phone = sanitize_text(data.get('phone', ''))
    password = data.get('password', 'Employee@123')
    dept = sanitize_text(data.get('department') or data.get('designation', 'Retail Banking Operations'))

    if not bank_id or not name or not email or not password:
        return False, "All required fields (bank_id, full_name, email, password) must be provided.", 400

    if not validate_email(email):
        return False, "Invalid email format.", 400

    try:
        with get_db_cursor(commit=False) as cursor:
            cursor.execute("SELECT employee_id FROM employees WHERE email = %s OR employee_code = %s;", (email, code))
            if cursor.fetchone():
                return False, "An employee with this code or email already exists.", 409

        pwd_hash = hash_password(password)

        with get_db_cursor(commit=True) as cursor:
            cursor.execute(
                INSERT_EMPLOYEE,
                (bank_id, code, name, email, phone, pwd_hash, dept)
            )
            new_emp_id = cursor.lastrowid

        log_user_activity('admin', admin_id, 'EMPLOYEE_PROVISION', f"Admin provisioned staff account: {name} ({code}) for Bank #{bank_id}.")

        payload = {"employee_id": new_emp_id, "employee_code": code, "full_name": name, "email": email}
        return True, payload, 201

    except Exception as e:
        return False, f"Failed to create employee: {str(e)}", 500


def set_employee_status(employee_id: int, new_status: str, admin_id: int) -> tuple[bool, str, int]:
    """Update bank employee status ('active' or 'suspended')."""
    if new_status not in ['active', 'suspended']:
        return False, "Invalid status. Must be 'active' or 'suspended'.", 400

    try:
        with get_db_cursor(commit=True) as cursor:
            cursor.execute(UPDATE_EMPLOYEE_STATUS, (new_status, employee_id))

        log_user_activity('admin', admin_id, 'EMPLOYEE_STATUS_CHANGE', f"Admin set employee #{employee_id} status to '{new_status}'.")
        return True, f"Employee status updated to {new_status}.", 200
    except Exception as e:
        return False, f"Failed to update employee status: {str(e)}", 500


FALLBACK_BANKS = [
    {"bank_id": 1, "bank_name": "HDFC Bank", "bank_code": "HDFC", "head_office": "Mumbai, Maharashtra", "status": "active"},
    {"bank_id": 2, "bank_name": "State Bank of India", "bank_code": "SBI", "head_office": "Mumbai, Maharashtra", "status": "active"},
    {"bank_id": 3, "bank_name": "ICICI Bank", "bank_code": "ICICI", "head_office": "Mumbai, Maharashtra", "status": "active"},
    {"bank_id": 4, "bank_name": "Axis Bank", "bank_code": "AXIS", "head_office": "Mumbai, Maharashtra", "status": "active"},
    {"bank_id": 5, "bank_name": "Kotak Mahindra Bank", "bank_code": "KOTAK", "head_office": "Mumbai, Maharashtra", "status": "active"}
]

def get_banks_directory() -> tuple[bool, list | str, int]:
    """Retrieve list of partner commercial banks."""
    try:
        with get_db_cursor(commit=False) as cursor:
            cursor.execute(GET_ALL_BANKS)
            banks = cursor.fetchall()
        return True, banks, 200
    except Exception as e:
        logger.warning(f"Database query failed, returning fallback banks list: {str(e)}")
        return True, FALLBACK_BANKS, 200


def get_reports_data() -> tuple[bool, dict | str, int]:
    """Generate aggregate breakdown analytics across institutions and policy categories."""
    try:
        with get_db_cursor(commit=False) as cursor:
            cursor.execute(GET_REPORT_BANK_BREAKDOWN)
            bank_breakdown = cursor.fetchall()

            cursor.execute(GET_REPORT_CATEGORY_BREAKDOWN)
            category_breakdown = cursor.fetchall()

        payload = {
            "bank_breakdown": bank_breakdown,
            "category_breakdown": category_breakdown
        }
        return True, payload, 200
    except Exception as e:
        return False, f"Failed to compile analytical reports: {str(e)}", 500


def get_policy_analytics() -> tuple[bool, list | str, int]:
    """Retrieve per-policy analytics data."""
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
                GROUP BY p.policy_id, b.bank_id
                ORDER BY total_enrollments DESC, average_rating DESC;
            """)
            analytics = cursor.fetchall()
        return True, analytics, 200
    except Exception as e:
        return False, f"Failed to compile policy analytics: {str(e)}", 500
