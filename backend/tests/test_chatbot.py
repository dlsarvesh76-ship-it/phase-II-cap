"""
AI Chatbot Dual-Pipeline & Compliance Tests.
Verifies grounded responses, offline deterministic fallback engine, and mandatory non-advisor regulatory notices.
"""
import unittest
from unittest.mock import patch, MagicMock
from contextlib import contextmanager
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from services.chatbot_service import ask_policy_chatbot, MANDATORY_DISCLAIMER

class TestChatbotEngine(unittest.TestCase):
    def test_offline_fallback_interest_rate_query(self):
        """TC-CHAT-01: Verify deterministic pattern matcher explains interest rates for active policy."""
        mock_policy = {
            'policy_id': 1,
            'policy_name': 'HDFC Regalia Home Loan',
            'policy_code': 'HDFC-HL-01',
            'policy_type': 'Home Loan',
            'description': 'Premium residential property loan.',
            'benefits': 'Low processing charges and zero foreclosure penalties.',
            'eligibility': 'Salaried individuals with min monthly income of 50k.',
            'terms_conditions': 'Floating rate linked to external benchmark.',
            'interest_rate': 8.45,
            'tenure_months': 240,
            'min_investment': 1000000.0,
            'max_investment': 50000000.0,
            'bank_name': 'HDFC Bank',
            'bank_code': 'HDFC'
        }

        @contextmanager
        def mock_cursor(commit=False):
            cursor = MagicMock()
            cursor.fetchone.return_value = mock_policy
            cursor.fetchall.return_value = []
            yield cursor

        with patch('services.chatbot_service.get_db_cursor', side_effect=mock_cursor):
            success, payload, code = ask_policy_chatbot(
                query="What is the interest rate on this loan?",
                client_id=1,
                policy_id=1
            )
            self.assertTrue(success)
            self.assertEqual(code, 200)
            self.assertEqual(payload['intent_detected'], 'policy_interest_rate')
            self.assertIn("8.45%", payload['response'])
            self.assertIn("HDFC Bank", payload['response'])
            self.assertIn("Notice:", payload['response'])

    def test_mandatory_regulatory_disclaimer_present(self):
        """TC-CHAT-02: Mandatory non-advisory disclaimer is appended to all responses."""
        @contextmanager
        def mock_cursor(commit=False):
            cursor = MagicMock()
            cursor.fetchone.return_value = None
            cursor.fetchall.return_value = []
            yield cursor

        with patch('services.chatbot_service.get_db_cursor', side_effect=mock_cursor):
            success, payload, _ = ask_policy_chatbot(query="Can you give me financial advice?")
            self.assertTrue(success)
            self.assertIn("Notice: This response is for educational and informational purposes", payload['response'])

    def test_empty_query_rejection(self):
        """TC-CHAT-03: Empty inquiry is rejected with HTTP 400."""
        success, payload, code = ask_policy_chatbot(query="")
        self.assertFalse(success)
        self.assertEqual(code, 400)

if __name__ == '__main__':
    unittest.main()
