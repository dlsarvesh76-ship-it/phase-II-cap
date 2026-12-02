"""
Security & Cryptographic Utilities.
Implements:
1. Werkzeug secure password hashing & verification (PBKDF2-SHA256).
2. Tamper-proof signed HMAC-SHA256 Bearer tokens with constant-time comparison.
"""
import base64
import hashlib
import hmac
import json
import secrets
import time
from werkzeug.security import generate_password_hash, check_password_hash

def hash_password(password: str) -> str:
    """
    Generate an industry-standard PBKDF2-SHA256 password hash using Werkzeug.
    """
    if not password:
        raise ValueError("Password cannot be empty.")
    return generate_password_hash(password, method='pbkdf2:sha256', salt_length=16)

def check_password(password: str, password_hash: str) -> bool:
    """
    Verify a plaintext password against a stored PBKDF2-SHA256 hash.
    Compatible with Werkzeug standards and backward-compatible with custom iterations.
    Uses constant-time comparison to prevent timing side-channel attacks.
    """
    if not password or not password_hash:
        return False

    try:
        # First attempt standard Werkzeug verification
        if check_password_hash(password_hash, password):
            return True
    except Exception:
        pass

    # Fallback verification for custom 3-part or 4-part legacy hashes
    try:
        parts = password_hash.split('$')
        if len(parts) == 3:
            algo_meta, salt, stored_hash = parts
            iterations = int(algo_meta.split(':')[2])
            check_bytes = hashlib.pbkdf2_hmac(
                'sha256',
                password.encode('utf-8'),
                salt.encode('utf-8'),
                iterations
            )
            return secrets.compare_digest(check_bytes.hex(), stored_hash)
        if len(parts) == 4:
            _, iters_str, salt, stored_hash = parts
            iterations = int(iters_str)
            check_bytes = hashlib.pbkdf2_hmac(
                'sha256',
                password.encode('utf-8'),
                salt.encode('utf-8'),
                iterations
            )
            return secrets.compare_digest(check_bytes.hex(), stored_hash)
    except Exception:
        return False

    return False

def generate_auth_token(user_id: int, role: str, email: str, secret_key: str, expires_in_hours: int = 24) -> str:
    """
    Generate an HMAC-SHA256 signed tamper-proof Bearer token.
    Claims include user_id, role, email, and expiration timestamp.
    """
    exp_timestamp = int(time.time()) + (expires_in_hours * 3600)
    claims = {
        "user_id": user_id,
        "role": role,
        "email": email,
        "exp": exp_timestamp
    }
    payload_json = json.dumps(claims, separators=(',', ':'))
    payload_b64 = base64.urlsafe_b64encode(payload_json.encode('utf-8')).decode('utf-8').rstrip('=')
    
    signature = hmac.new(
        secret_key.encode('utf-8'),
        payload_b64.encode('utf-8'),
        hashlib.sha256
    ).hexdigest()
    
    return f"{payload_b64}.{signature}"

def verify_auth_token(token: str, secret_key: str) -> dict | None:
    """
    Verify and decode HMAC-SHA256 signed Bearer token.
    Returns decoded claims dictionary if valid and unexpired, else None.
    Uses constant-time comparison to prevent timing attacks.
    """
    if not token or '.' not in token:
        return None
    
    try:
        payload_b64, signature = token.split('.', 1)
        expected_sig = hmac.new(
            secret_key.encode('utf-8'),
            payload_b64.encode('utf-8'),
            hashlib.sha256
        ).hexdigest()
        
        # Constant-time comparison to prevent timing side-channel attacks
        if not hmac.compare_digest(signature, expected_sig):
            return None
        
        # Restore base64 padding
        padding = 4 - (len(payload_b64) % 4)
        if padding != 4:
            payload_b64 += '=' * padding
            
        payload_json = base64.urlsafe_b64decode(payload_b64.encode('utf-8')).decode('utf-8')
        claims = json.loads(payload_json)
        
        # Check token expiration
        if claims.get("exp", 0) < int(time.time()):
            return None
            
        return claims
    except Exception:
        return None
