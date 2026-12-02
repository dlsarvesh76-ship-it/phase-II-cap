"""
Policy Domain Service & Search Tests.
Verifies policy search filtering, pagination, and policy existence checks.
"""
import unittest
from unittest.mock import patch, MagicMock
from contextlib import contextmanager
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from services.policy_service import (
    search_policies,
    get_policy_by_id
)

class TestPolicyService(unittest.TestCase):
    def test_search_policies_pagination_defaults(self):
        """TC-POL-03: Search policies returns structured pagination payload."""
        @contextmanager
        def mock_cursor(commit=False):
            cursor = MagicMock()
            cursor.fetchone.return_value = {'total': 25}
            cursor.fetchall.return_value = [
                {
                    'policy_id': 1,
                    'bank_id': 1,
                    'policy_name': 'Test Policy',
                    'policy_code': 'TP-01',
                    'policy_type': 'Fixed Deposit',
                    'description': 'A test FD policy.',
                    'benefits': 'High returns.',
                    'eligibility': 'Adults.',
                    'terms_conditions': 'Standard terms.',
                    'min_investment': 1000,
                    'max_investment': 1000000,
                    'interest_rate': 7.1,
                    'tenure_months': 12,
                    'status': 'active',
                    'created_at': None,
                    'updated_at': None,
                    'bank_name': 'SBI',
                    'bank_code': 'SBI',
                    'logo_url': None,
                    'average_rating': 4.5,
                    'total_ratings': 10,
                    'total_reviews': 3
                }
            ]
            yield cursor

        with patch('services.policy_service.get_db_cursor', side_effect=mock_cursor):
            success, payload, code = search_policies({'page': 1, 'limit': 10})
            self.assertTrue(success)
            self.assertEqual(code, 200)
            self.assertIn("policies", payload)
            self.assertIn("pagination", payload)
            self.assertEqual(payload['pagination']['total'], 25)
            self.assertEqual(payload['pagination']['page'], 1)
            self.assertEqual(payload['pagination']['limit'], 10)
            self.assertEqual(payload['pagination']['total_pages'], 3)

    def test_get_policy_by_id_not_found(self):
        """TC-POL-04: Non-existent policy returns 404."""
        @contextmanager
        def mock_cursor(commit=False):
            cursor = MagicMock()
            cursor.fetchone.return_value = None
            yield cursor

        with patch('services.policy_service.get_db_cursor', side_effect=mock_cursor):
            success, msg, code = get_policy_by_id(99999)
            self.assertFalse(success)
            self.assertEqual(code, 404)
            self.assertIn("not found", msg.lower())

if __name__ == '__main__':
    unittest.main()
