"""
Client Profile and Portfolio Tests.
Verifies client profile retrieval, input validation for profile updates, and portfolio operations.
"""
import unittest
from unittest.mock import patch, MagicMock
from contextlib import contextmanager
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from services.client_service import (
    get_client_profile_by_id,
    update_client_profile,
    get_client_dashboard_data
)

class TestClientService(unittest.TestCase):
    def test_client_profile_not_found(self):
        """TC-CLI-01: Profile retrieval returns 404 if client does not exist."""
        @contextmanager
        def mock_cursor(commit=False):
            cursor = MagicMock()
            cursor.fetchone.return_value = None
            yield cursor

        with patch('services.client_service.get_db_cursor', side_effect=mock_cursor):
            success, result, code = get_client_profile_by_id(999999)
            self.assertFalse(success)
            self.assertEqual(code, 404)

    def test_client_profile_update_validation_empty_name(self):
        """TC-CLI-02: Profile update with empty full name is rejected with 400."""
        success, msg, code = update_client_profile(1, {"full_name": "", "phone": "9876543210"})
        self.assertFalse(success)
        self.assertEqual(code, 400)
        self.assertIn("Full name cannot be empty", msg)

    def test_client_profile_update_validation_invalid_phone(self):
        """TC-CLI-03: Profile update with invalid phone number format is rejected."""
        success, msg, code = update_client_profile(1, {"full_name": "Rohan Sharma", "phone": "12345"})
        self.assertFalse(success)
        self.assertEqual(code, 400)
        self.assertIn("phone number", msg.lower())

    def test_client_profile_update_negative_income(self):
        """TC-CLI-04: Negative annual income is rejected."""
        success, msg, code = update_client_profile(1, {
            "full_name": "Rohan Sharma",
            "phone": "9876543210",
            "annual_income": -50000.0
        })
        self.assertFalse(success)
        self.assertEqual(code, 400)
        self.assertIn("negative", msg.lower())

if __name__ == '__main__':
    unittest.main()
