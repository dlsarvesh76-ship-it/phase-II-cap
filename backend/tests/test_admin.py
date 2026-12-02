"""
Administrator Governance & Moderation Tests.
Verifies status updates, employee provisioning validation, and reporting services.
"""
import unittest
from unittest.mock import patch, MagicMock
from contextlib import contextmanager
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from services.admin_service import (
    set_client_status,
    set_employee_status,
    provision_new_employee
)

class TestAdminService(unittest.TestCase):
    def test_invalid_client_status(self):
        """TC-ADM-01: Updating client status to an invalid value is rejected with 400."""
        success, msg, code = set_client_status(1, "invalid_status", 1)
        self.assertFalse(success)
        self.assertEqual(code, 400)

    def test_invalid_employee_status(self):
        """TC-ADM-02: Updating employee status to an invalid value is rejected with 400."""
        success, msg, code = set_employee_status(1, "banned", 1)
        self.assertFalse(success)
        self.assertEqual(code, 400)

    def test_provision_employee_missing_fields(self):
        """TC-ADM-03: Provisioning an employee without required fields fails with 400."""
        success, msg, code = provision_new_employee({
            "bank_id": 1,
            "full_name": "Test Staff"
            # Missing email, employee_code, password
        }, 1)
        self.assertFalse(success)
        self.assertEqual(code, 400)

    def test_provision_employee_invalid_email(self):
        """TC-ADM-04: Provisioning an employee with malformed email fails with 400."""
        success, msg, code = provision_new_employee({
            "bank_id": 1,
            "employee_code": "EMP-99",
            "full_name": "Test Staff",
            "email": "not-an-email",
            "password": "Password@123"
        }, 1)
        self.assertFalse(success)
        self.assertEqual(code, 400)
        self.assertIn("email format", msg.lower())

if __name__ == '__main__':
    unittest.main()
