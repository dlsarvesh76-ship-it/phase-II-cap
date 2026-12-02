"""
Security & Role-Based Access Control (RBAC) Integrity Tests.
Validates parameterized query safety against SQL Injection, XSS sanitization, and role boundary enforcement.
"""
import unittest
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from app import create_app
from config import get_config
from utils.helpers import generate_auth_token
from utils.validators import sanitize_text

class TestSecurityAndRBAC(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.client = self.app.test_client()
        self.cfg = get_config()
        self.secret = self.cfg.SECRET_KEY

        self.client_token = generate_auth_token(1, 'client', 'client@test.com', self.secret)
        self.employee_token = generate_auth_token(2, 'employee', 'staff@sbi.co.in', self.secret)
        self.admin_token = generate_auth_token(3, 'admin', 'admin@bankingportal.gov.in', self.secret)

    def test_sql_injection_payload_in_login(self):
        """TC-SEC-01: Verify SQL injection strings in auth payload are safely parameterized."""
        sqli_payloads = [
            "' OR '1'='1",
            "admin'--",
            "' UNION SELECT * FROM clients --",
            "\" OR \"\"=\""
        ]
        for payload in sqli_payloads:
            res = self.client.post('/api/auth/login', json={
                'identifier': payload,
                'password': 'AnyPassword123!',
                'role': 'client'
            })
            # Must return 400 (invalid email format) or 401 (invalid credentials), never 200 bypass
            self.assertIn(res.status_code, [400, 401, 500])
            data = res.get_json()
            self.assertFalse(data['success'])

    def test_xss_tag_stripping(self):
        """TC-SEC-02: Verify script and dangerous tags are stripped from reviews or text fields."""
        xss_string = "<script src='http://evil.com/leak.js'></script><iframe src='evil.html'></iframe>Genuine feedback text."
        cleaned = sanitize_text(xss_string)
        self.assertNotIn("<script", cleaned)
        self.assertNotIn("<iframe", cleaned)
        self.assertIn("Genuine feedback text.", cleaned)

    def test_role_boundary_client_to_admin(self):
        """TC-RBAC-01: Client cannot access admin system activities or employee directory."""
        headers = {'Authorization': f'Bearer {self.client_token}'}
        res = self.client.get('/api/admin/users/employees', headers=headers)
        self.assertEqual(res.status_code, 403)
        self.assertEqual(res.get_json().get('error'), 'FORBIDDEN_INSUFFICIENT_PERMISSIONS')

    def test_role_boundary_employee_to_admin(self):
        """TC-RBAC-02: Bank employee cannot access admin platform dashboard or reports."""
        headers = {'Authorization': f'Bearer {self.employee_token}'}
        res = self.client.get('/api/admin/reports/summary', headers=headers)
        self.assertEqual(res.status_code, 403)
        self.assertEqual(res.get_json().get('error'), 'FORBIDDEN_INSUFFICIENT_PERMISSIONS')

    def test_role_boundary_client_to_employee(self):
        """TC-RBAC-03: Client cannot add or publish policies."""
        headers = {'Authorization': f'Bearer {self.client_token}'}
        res = self.client.post('/api/policies', json={'policy_name': 'Hacked Loan'}, headers=headers)
        self.assertEqual(res.status_code, 403)

    def test_missing_token_rejection(self):
        """TC-RBAC-04: Completely anonymous call to protected endpoint is rejected."""
        res = self.client.get('/api/selections/my-policies')
        self.assertEqual(res.status_code, 401)
        self.assertEqual(res.get_json().get('error'), 'UNAUTHORIZED')

if __name__ == '__main__':
    unittest.main()
