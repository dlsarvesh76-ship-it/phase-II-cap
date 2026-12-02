"""
Bank Employee Domain and Tenancy Boundary Tests.
Verifies institutional isolation and employee-specific operations.
"""
import unittest
from unittest.mock import patch, MagicMock
from contextlib import contextmanager
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from services.employee_service import (
    create_employee_policy,
    update_employee_policy,
    delete_employee_policy
)
from database.db_connection import MongoCursorAdapter

class TestEmployeeService(unittest.TestCase):
    def test_employee_policy_creation_without_bank(self):
        """TC-EMP-01: Employee without bank affiliation cannot create a policy."""
        with patch('services.employee_service.get_employee_by_id', return_value=None):
            success, msg, code = create_employee_policy(1, {
                "policy_name": "Test Policy",
                "policy_code": "TEST-01"
            })
            self.assertFalse(success)
            self.assertEqual(code, 403)

    def test_employee_cross_bank_modification_denied(self):
        """TC-EMP-02: Bank employee cannot modify a policy belonging to another bank."""
        mock_emp = MagicMock()
        mock_emp.bank_id = 1
        mock_emp.employee_id = 10

        @contextmanager
        def mock_cursor(commit=False):
            cursor = MagicMock()
            # Policy belongs to bank_id 2, but employee belongs to bank_id 1
            cursor.fetchone.return_value = {
                'policy_id': 50,
                'bank_id': 2,
                'policy_name': 'Other Bank Loan',
                'policy_code': 'OB-01'
            }
            yield cursor

        with patch('services.employee_service.get_employee_by_id', return_value=mock_emp):
            with patch('services.employee_service.get_db_cursor', side_effect=mock_cursor):
                success, msg, code = update_employee_policy(10, 50, {"policy_name": "Updated"})
                self.assertFalse(success)
                self.assertEqual(code, 403)
                self.assertIn("belonging to other banks", msg)

    def test_employee_cross_bank_deletion_denied(self):
        """TC-EMP-03: Bank employee cannot archive a policy belonging to another bank."""
        mock_emp = MagicMock()
        mock_emp.bank_id = 1
        mock_emp.employee_id = 10

        @contextmanager
        def mock_cursor(commit=False):
            cursor = MagicMock()
            # Policy belongs to bank_id 3
            cursor.fetchone.return_value = {
                'policy_id': 60,
                'bank_id': 3,
                'policy_name': 'Another Bank Policy'
            }
            yield cursor

        with patch('services.employee_service.get_employee_by_id', return_value=mock_emp):
            with patch('services.employee_service.get_db_cursor', side_effect=mock_cursor):
                success, msg, code = delete_employee_policy(10, 60)
                self.assertFalse(success)
                self.assertEqual(code, 403)


class TestMongoPolicyAdapter(unittest.TestCase):
    def setUp(self):
        self.db = MagicMock()

    def test_policy_code_lookup_filters_by_code(self):
        existing_policy = {"policy_id": 7, "policy_code": "350N7638"}

        def find_policies(query_filter):
            results = MagicMock()
            results.sort.return_value = (
                [existing_policy]
                if query_filter == {"policy_code": "350N7638"}
                else []
            )
            return results

        self.db.policies.find.side_effect = find_policies
        self.db.banks.find_one.return_value = None
        self.db.ratings.find.return_value = []
        self.db.reviews.count_documents.return_value = 0
        self.db.policy_selections.count_documents.return_value = 0

        cursor = MongoCursorAdapter(self.db)
        cursor.execute(
            "SELECT policy_id FROM policies WHERE policy_code = %s;",
            ("350N7638",)
        )

        self.db.policies.find.assert_called_once_with({"policy_code": "350N7638"})
        self.assertEqual(cursor.fetchone()["policy_id"], 7)

        cursor.execute(
            "SELECT policy_id FROM policies WHERE policy_code = %s;",
            ("NEW-CODE",)
        )
        self.assertIsNone(cursor.fetchone())
        self.assertEqual(
            [call.args[0] for call in self.db.policies.find.call_args_list],
            [{"policy_code": "350N7638"}, {"policy_code": "NEW-CODE"}]
        )

    def test_policy_insert_uses_service_parameter_order(self):
        values = (
            12, "Home Loan", "350N7638", "Home Loan", "Description",
            "Benefits", "Eligibility", "Terms", 5000, 100000, 8.5, 240, "active"
        )
        cursor = MongoCursorAdapter(self.db)

        with patch("database.db_connection.get_next_sequence_value", return_value=42):
            cursor.execute(
                """INSERT INTO policies (
                    bank_id, policy_name, policy_code, policy_type, description,
                    benefits, eligibility, terms_conditions, min_investment, max_investment,
                    interest_rate, tenure_months, status
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s);""",
                values
            )

        policy = self.db.policies.insert_one.call_args.args[0]
        self.assertEqual(policy["policy_id"], 42)
        self.assertEqual(policy["bank_id"], 12)
        self.assertIsNone(policy["employee_id"])
        self.assertEqual(policy["policy_name"], "Home Loan")
        self.assertEqual(policy["policy_code"], "350N7638")
        self.assertEqual(policy["interest_rate"], 8.5)
        self.assertEqual(policy["tenure_months"], 240)
        self.assertEqual(policy["status"], "active")


if __name__ == '__main__':
    unittest.main()
