"""
Authentication & Authorization Security Tests.
Verifies PBKDF2-SHA256 password hashing, HMAC token issuance/verification, and RBAC enforcement.
"""
import unittest
import time
import sys
from pathlib import Path

# Add backend to sys.path
BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from utils.password import hash_password, check_password
from utils.helpers import generate_auth_token, verify_auth_token
from app import create_app
from config import get_config

class TestAuthSecurity(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.client = self.app.test_client()
        self.cfg = get_config()
        self.secret = self.cfg.SECRET_KEY

    def test_password_hashing_and_verification(self):
        """TC-AUTH-01: Verify salted PBKDF2-SHA256 hashing and constant-time match."""
        password = "SecurePassword@2026"
        hash_val = hash_password(password)

        self.assertIsNotNone(hash_val)
        self.assertTrue(hash_val.startswith("pbkdf2:sha256:"))

        # Correct password verification
        self.assertTrue(check_password(password, hash_val))

        # Incorrect password verification
        self.assertFalse(check_password("WrongPassword@123", hash_val))

        # Different salts produce different hashes for identical passwords
        hash_val2 = hash_password(password)
        self.assertNotEqual(hash_val, hash_val2)

    def test_token_issuance_and_claims(self):
        """TC-AUTH-02: Verify HMAC-SHA256 signed Bearer tokens."""
        user_id = 42
        role = "client"
        email = "test.client@example.com"

        token = generate_auth_token(user_id, role, email, self.secret, expires_in_hours=1)
        self.assertIsInstance(token, str)

        claims = verify_auth_token(token, self.secret)
        self.assertIsNotNone(claims)
        self.assertEqual(claims['user_id'], user_id)
        self.assertEqual(claims['role'], role)
        self.assertEqual(claims['email'], email)
        self.assertGreater(claims['exp'], time.time())

    def test_tampered_token_rejection(self):
        """TC-AUTH-03: Verify tampered token signatures are strictly rejected."""
        token = generate_auth_token(1, "client", "client@test.com", self.secret)
        parts = token.split('.')
        # Tamper payload
        tampered = parts[0] + "tamper." + parts[1]
        self.assertIsNone(verify_auth_token(tampered, self.secret))

    def test_unauthenticated_protected_route(self):
        """TC-AUTH-04: Protected routes reject requests without Authorization header."""
        res = self.client.get('/api/clients/profile')
        self.assertEqual(res.status_code, 401)
        data = res.get_json()
        self.assertFalse(data['success'])
        self.assertEqual(data.get('error'), 'UNAUTHORIZED')

    def test_rbac_privilege_boundary(self):
        """TC-AUTH-05: Client tokens are forbidden from accessing admin endpoints."""
        client_token = generate_auth_token(1, 'client', 'client@test.com', self.secret)
        headers = {'Authorization': f'Bearer {client_token}'}

        res = self.client.get('/api/admin/dashboard', headers=headers)
        self.assertEqual(res.status_code, 403)
        data = res.get_json()
        self.assertFalse(data['success'])
        self.assertEqual(data.get('error'), 'FORBIDDEN_INSUFFICIENT_PERMISSIONS')

if __name__ == '__main__':
    unittest.main()
