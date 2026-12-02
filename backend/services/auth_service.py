"""
Authentication Service.
Handles Client Registration, Multi-Role Login Verification, and Token Generation.
"""
from flask import current_app
from config import get_config
from database.db_connection import get_db_cursor
from database.db_queries import (
    FIND_CLIENT_BY_EMAIL,
    FIND_CLIENT_BY_ID,
    INSERT_CLIENT,
    FIND_EMPLOYEE_BY_IDENTIFIER,
    FIND_ADMIN_BY_IDENTIFIER
)
from utils.security import hash_password, check_password, generate_auth_token
from utils.validators import validate_email, validate_password_strength, validate_phone, sanitize_text
from services.activity_service import log_user_activity


def _get_active_config():
    """Retrieve active configuration object dynamically."""
    try:
        if current_app:
            return current_app.config
    except Exception:
        pass
    return get_config()


def register_client(data: dict) -> tuple[bool, dict | str, int]:
    """
    Register a new retail banking client account.
    Validates input parameters, checks for duplicate accounts, hashes password, and persists to MySQL.
    """
    full_name = sanitize_text(data.get('full_name', ''))
    email = sanitize_text(data.get('email', '')).lower()
    phone = sanitize_text(data.get('phone', ''))
    password = data.get('password', '')
    dob = data.get('date_of_birth')
    occupation = sanitize_text(data.get('occupation', 'Salaried Professional'))
    annual_income = data.get('annual_income', 0.0)
    address = sanitize_text(data.get('address', ''))

    # Validation Checks
    if not full_name:
        return False, "Full Name is required.", 400
    if not validate_email(email):
        return False, "Invalid email address format.", 400
    if not validate_phone(phone):
        return False, "Invalid phone number. Please enter a valid 10-digit Indian phone number.", 400
    
    is_strong, msg = validate_password_strength(password)
    if not is_strong:
        return False, msg, 400

    try:
        annual_income = float(annual_income)
    except (ValueError, TypeError):
        annual_income = 0.0

    try:
        with get_db_cursor(commit=False) as cursor:
            # Check for existing email or phone
            cursor.execute("SELECT client_id, email, phone FROM clients WHERE email = %s OR phone = %s;", (email, phone))
            existing = cursor.fetchone()
            if existing:
                if existing['email'] == email:
                    return False, "An account with this email address already exists.", 409
                if existing['phone'] == phone:
                    return False, "An account with this phone number already exists.", 409

        # Hash password securely using PBKDF2-SHA256
        pwd_hash = hash_password(password)

        # Insert new client
        with get_db_cursor(commit=True) as cursor:
            cursor.execute(
                INSERT_CLIENT,
                (full_name, email, phone, pwd_hash, dob, occupation, annual_income, address)
            )
            client_id = cursor.lastrowid

        # Generate Authentication Token
        cfg = _get_active_config()
        secret_key = cfg.get('SECRET_KEY') if isinstance(cfg, dict) else cfg.SECRET_KEY
        exp_hours = cfg.get('JWT_EXPIRATION_HOURS', 24) if isinstance(cfg, dict) else getattr(cfg, 'JWT_EXPIRATION_HOURS', 24)

        token = generate_auth_token(
            user_id=client_id,
            role='client',
            email=email,
            secret_key=secret_key,
            expires_in_hours=exp_hours
        )

        # Log Activity
        log_user_activity('client', client_id, 'REGISTER', f"New client registered: {full_name} ({email})")

        user_info = {
            "client_id": client_id,
            "full_name": full_name,
            "email": email,
            "phone": phone,
            "occupation": occupation,
            "annual_income": annual_income,
            "role": "client"
        }

        return True, {"token": token, "user": user_info}, 201

    except Exception as e:
        return False, f"Registration failed due to database error: {str(e)}", 500


def authenticate_user(identifier: str, password: str, role: str) -> tuple[bool, dict | str, int]:
    """
    Authenticate user across three supported roles: 'client', 'employee', 'admin'.
    Validates password hash against MySQL records and returns signed Bearer token.
    """
    identifier = sanitize_text(identifier)
    if not identifier or not password:
        return False, "Username/Email and Password are required.", 400

    role = role.lower().strip()
    if role not in ['client', 'employee', 'admin']:
        return False, "Invalid role specified.", 400

    try:
        user_row = None
        user_id = None
        user_email = ""
        user_display_name = ""

        with get_db_cursor(commit=False) as cursor:
            if role == 'client':
                cursor.execute(FIND_CLIENT_BY_EMAIL, (identifier.lower(),))
                user_row = cursor.fetchone()
                if user_row:
                    user_id = user_row['client_id']
                    user_email = user_row['email']
                    user_display_name = user_row['full_name']

            elif role == 'employee':
                cursor.execute(FIND_EMPLOYEE_BY_IDENTIFIER, (identifier, identifier))
                user_row = cursor.fetchone()
                if user_row:
                    user_id = user_row['employee_id']
                    user_email = user_row['email']
                    user_display_name = user_row['full_name']

            elif role == 'admin':
                cursor.execute(FIND_ADMIN_BY_IDENTIFIER, (identifier, identifier))
                user_row = cursor.fetchone()
                if user_row:
                    user_id = user_row['admin_id']
                    user_email = user_row['email']
                    user_display_name = user_row['full_name']

        if not user_row:
            return False, "Invalid login credentials. User account not found.", 401

        # Check account status
        if user_row.get('status') != 'active':
            return False, f"Account is {user_row.get('status')}. Please contact customer administration.", 403

        # Verify password
        if not check_password(password, user_row['password_hash']):
            return False, "Invalid login credentials. Incorrect password.", 401

        # Generate Token
        cfg = _get_active_config()
        secret_key = cfg.get('SECRET_KEY') if isinstance(cfg, dict) else cfg.SECRET_KEY
        exp_hours = cfg.get('JWT_EXPIRATION_HOURS', 24) if isinstance(cfg, dict) else getattr(cfg, 'JWT_EXPIRATION_HOURS', 24)

        token = generate_auth_token(
            user_id=user_id,
            role=role,
            email=user_email,
            secret_key=secret_key,
            expires_in_hours=exp_hours
        )

        # Build clean user profile payload (strip password_hash)
        clean_user = dict(user_row)
        clean_user.pop('password_hash', None)
        clean_user['role'] = role

        # Log Activity
        log_user_activity(role, user_id, 'LOGIN', f"{role.capitalize()} {user_display_name} logged in successfully.")

        return True, {"token": token, "user": clean_user}, 200

    except Exception as e:
        return False, f"Authentication error: {str(e)}", 500


def get_current_user_profile(user_id: int, role: str) -> tuple[bool, dict | str, int]:
    """Retrieve the full sanitized profile of an authenticated user."""
    try:
        with get_db_cursor(commit=False) as cursor:
            if role == 'client':
                cursor.execute(FIND_CLIENT_BY_ID, (user_id,))
            elif role == 'employee':
                cursor.execute(
                    """
                    SELECT e.employee_id, e.bank_id, e.employee_code, e.full_name, e.email, e.phone, e.department, e.status,
                           b.bank_name, b.bank_code
                    FROM employees e
                    JOIN banks b ON e.bank_id = b.bank_id
                    WHERE e.employee_id = %s;
                    """,
                    (user_id,)
                )
            elif role == 'admin':
                cursor.execute(
                    "SELECT admin_id, username, full_name, email, role_level, status FROM admins WHERE admin_id = %s;",
                    (user_id,)
                )
            else:
                return False, "Unknown user role.", 400

            row = cursor.fetchone()
            if not row:
                return False, "User profile not found.", 404

            row['role'] = role
            return True, row, 200

    except Exception as e:
        return False, f"Failed to retrieve user profile: {str(e)}", 500
