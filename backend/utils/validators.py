"""
Input Validation and Sanitization Utility.
Enforces RFC-compliant email, password complexity, phone numbers, and data types.
"""
import re

EMAIL_REGEX = re.compile(r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+(?:\.[a-zA-Z0-9-]+)+$")
PHONE_REGEX = re.compile(r"^(\+91[\-\s]?)?[6789]\d{9}$")

def validate_email(email: str) -> bool:
    """Validate email format using regex."""
    if not email or not isinstance(email, str):
        return False
    clean = email.strip()
    if '..' in clean:
        return False
    return bool(EMAIL_REGEX.match(clean))

def validate_password_strength(password: str) -> tuple[bool, str]:
    """
    Validate password meets banking academic security requirements:
    - At least 8 characters
    - At least one uppercase letter
    - At least one lowercase letter
    - At least one digit
    - At least one special symbol
    """
    if not password or len(password) < 8:
        return False, "Password must be at least 8 characters long."
    if not re.search(r"[A-Z]", password):
        return False, "Password must contain at least one uppercase letter (A-Z)."
    if not re.search(r"[a-z]", password):
        return False, "Password must contain at least one lowercase letter (a-z)."
    if not re.search(r"\d", password):
        return False, "Password must contain at least one numeric digit (0-9)."
    if not re.search(r"[@$!%*?&#^()_+\-=\[\]{}|;:,.<>/]", password):
        return False, "Password must contain at least one special symbol (@$!%*?&#, etc.)."
    return True, "Password meets security complexity requirements."

def validate_phone(phone: str) -> bool:
    """Validate standard Indian 10-digit mobile number, optionally prefixed with +91."""
    if not phone or not isinstance(phone, str):
        return False
    clean_phone = phone.strip()
    return bool(PHONE_REGEX.match(clean_phone))

def sanitize_text(text: str, max_length: int = 2000) -> str:
    """Strip leading/trailing whitespace, null bytes, and HTML/script tags."""
    if text is None:
        return ""
    clean = str(text).strip().replace("\x00", "")
    clean = re.sub(r"<(script|style).*?>.*?</\1>", "", clean, flags=re.DOTALL | re.IGNORECASE)
    clean = re.sub(r"<[^>]*?>", "", clean)
    return clean[:max_length]

def validate_range(val, min_val: float, max_val: float) -> bool:
    """Validate numerical boundary limits."""
    try:
        num = float(val)
        return min_val <= num <= max_val
    except (ValueError, TypeError):
        return False

def validate_integer_id(val) -> tuple[bool, int | None]:
    """Validate that value is a positive integer ID."""
    try:
        num = int(val)
        if num > 0:
            return True, num
        return False, None
    except (ValueError, TypeError):
        return False, None

def validate_rating_score(val) -> tuple[bool, int | None]:
    """Validate rating score is an integer between 1 and 5."""
    try:
        num = int(val)
        if 1 <= num <= 5:
            return True, num
        return False, None
    except (ValueError, TypeError):
        return False, None

