"""
Rating Domain Service Tests.
Verifies rating value boundary limits (1 to 5 stars), malformed input handling,
and policy existence checks.
"""
import unittest
from unittest.mock import patch, MagicMock
from contextlib import contextmanager
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from services.rating_service import (
    submit_policy_rating,
    get_policy_rating_summary
)

class TestRatingService(unittest.TestCase):
    def test_rating_out_of_bounds_high(self):
        """TC-RAT-01: Rating score greater than 5 is rejected with 400."""
        success, msg, code = submit_policy_rating(1, 1, 6)
        self.assertFalse(success)
        self.assertEqual(code, 400)
        self.assertIn("between 1 and 5", msg)

    def test_rating_out_of_bounds_low(self):
        """TC-RAT-02: Rating score less than 1 is rejected with 400."""
        success, msg, code = submit_policy_rating(1, 1, 0)
        self.assertFalse(success)
        self.assertEqual(code, 400)
        self.assertIn("between 1 and 5", msg)

    def test_rating_policy_not_found(self):
        """TC-RAT-03: Submitting rating for non-existent policy returns 404."""
        @contextmanager
        def mock_cursor(commit=False):
            cursor = MagicMock()
            cursor.fetchone.return_value = None
            yield cursor

        with patch('services.rating_service.get_db_cursor', side_effect=mock_cursor):
            success, msg, code = submit_policy_rating(1, 99999, 4)
            self.assertFalse(success)
            self.assertEqual(code, 404)
            self.assertIn("does not exist", msg)

    def test_rating_summary_policy_not_found(self):
        """TC-RAT-04: Fetching rating summary for non-existent policy returns 404."""
        @contextmanager
        def mock_cursor(commit=False):
            cursor = MagicMock()
            cursor.fetchone.return_value = None
            yield cursor

        with patch('services.rating_service.get_db_cursor', side_effect=mock_cursor):
            success, msg, code = get_policy_rating_summary(99999)
            self.assertFalse(success)
            self.assertEqual(code, 404)

if __name__ == '__main__':
    unittest.main()
