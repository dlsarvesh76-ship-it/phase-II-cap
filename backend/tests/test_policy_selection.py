"""
Policy Management & Selection Tests.
Verifies Policy domain model validation, Policy Selection constraints, and recommendation matching logic.
"""
import unittest
from unittest.mock import patch, MagicMock
from contextlib import contextmanager
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from models.policy_model import Policy
from models.selection_model import PolicySelection
from services.recommendation_service import get_client_recommendations

class TestPolicySelection(unittest.TestCase):
    def test_policy_validation_success(self):
        """TC-POL-01: Valid policy object passes all business constraints."""
        policy = Policy(
            bank_id=1,
            policy_name="SBI Scholar Education Loan",
            policy_code="SBI-EDU-01",
            policy_type="Education Loan",
            description="Specialized higher education loan for premier institutions.",
            benefits="100% financing including tuition and living costs.",
            eligibility="Indian national secured admission to approved premier institute.",
            terms_conditions="Repayment holiday during study plus 12 months.",
            interest_rate=8.15,
            tenure_months=180,
            min_investment=50000.0,
            max_investment=4000000.0
        )
        is_valid, err = policy.validate()
        self.assertTrue(is_valid, f"Expected valid policy but got error: {err}")

    def test_policy_validation_failure_rate_out_of_bounds(self):
        """TC-POL-02: Policy with negative or exorbitant interest rate is rejected."""
        policy = Policy(
            bank_id=1,
            policy_name="Invalid Rate Loan",
            policy_code="INV-01",
            policy_type="Home Loan",
            description="Test",
            benefits="Test",
            eligibility="Test",
            terms_conditions="Test",
            interest_rate=-5.0,  # Invalid negative
            tenure_months=120
        )
        is_valid, err = policy.validate()
        self.assertFalse(is_valid)
        self.assertIn("Interest rate", err)

    def test_selection_validation(self):
        """TC-SEL-01: Verify client policy enrollment validation."""
        valid_sel = PolicySelection(client_id=1, policy_id=5, client_notes="Preferred loan option.")
        is_valid, _ = valid_sel.validate()
        self.assertTrue(is_valid)

        invalid_sel = PolicySelection(client_id=None, policy_id=5)
        is_valid2, _ = invalid_sel.validate()
        self.assertFalse(is_valid2)

    def test_recommendation_scoring_student_alignment(self):
        """TC-REC-01: Verify student occupation boosts Education Loan suitability score."""
        mock_client = {
            'client_id': 1,
            'full_name': 'Anita Roy',
            'occupation': 'Student',
            'annual_income': 0.0
        }
        mock_policies = [
            {
                'policy_id': 1,
                'bank_id': 1,
                'policy_name': 'SBI Scholar Education Loan',
                'policy_code': 'SBI-EDU-01',
                'policy_type': 'Education Loan',
                'description': 'Student loan',
                'benefits': 'Tuition coverage',
                'eligibility': 'Enrolled student',
                'terms_conditions': 'Moratorium',
                'min_investment': 50000.0,
                'max_investment': 2000000.0,
                'interest_rate': 8.15,
                'tenure_months': 180,
                'bank_name': 'State Bank of India',
                'bank_code': 'SBI',
                'average_rating': 4.6
            }
        ]

        @contextmanager
        def mock_cursor(commit=False):
            cursor = MagicMock()
            cursor.fetchone.return_value = mock_client
            cursor.fetchall.return_value = mock_policies
            yield cursor

        with patch('services.recommendation_service.get_db_cursor', side_effect=mock_cursor):
            success, recommendations, code = get_client_recommendations(1)
            self.assertTrue(success)
            self.assertEqual(code, 200)
            self.assertGreaterEqual(recommendations[0]['match_score'], 90)
            self.assertIn("student", recommendations[0]['match_reason'].lower())

if __name__ == '__main__':
    unittest.main()
