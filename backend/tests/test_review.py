"""
Review Domain Service Tests.
Verifies review submission, content validation, policy existence, and moderation.
"""
import unittest
from unittest.mock import patch, MagicMock
from contextlib import contextmanager
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from services.review_service import (
    submit_client_review,
    update_moderation_status,
    get_policy_reviews_feed
)

class TestReviewService(unittest.TestCase):
    def test_review_empty_title_rejected(self):
        """TC-REV-01: Review with empty title is rejected with 400."""
        success, msg, code = submit_client_review(
            client_id=1,
            policy_id=1,
            review_title="",
            review_text="This is an honest review of the banking product."
        )
        self.assertFalse(success)
        self.assertEqual(code, 400)
        self.assertIn("title", msg.lower())

    def test_review_empty_text_rejected(self):
        """TC-REV-02: Review with empty text body is rejected with 400."""
        success, msg, code = submit_client_review(
            client_id=1,
            policy_id=1,
            review_title="Good policy",
            review_text=""
        )
        self.assertFalse(success)
        self.assertEqual(code, 400)
        self.assertIn("description", msg.lower())


    def test_review_policy_not_found(self):
        """TC-REV-03: Review for non-existent policy returns 404."""
        @contextmanager
        def mock_cursor(commit=False):
            cursor = MagicMock()
            cursor.fetchone.return_value = None
            yield cursor

        with patch('services.review_service.get_db_cursor', side_effect=mock_cursor):
            success, msg, code = submit_client_review(
                client_id=1,
                policy_id=99999,
                review_title="Great experience",
                review_text="Very good loan processing and helpful staff."
            )
            self.assertFalse(success)
            self.assertEqual(code, 404)

    def test_invalid_moderation_status(self):
        """TC-REV-04: Updating review to an invalid status returns 400."""
        success, msg, code = update_moderation_status(1, "unknown_status", 1)
        self.assertFalse(success)
        self.assertEqual(code, 400)
        self.assertIn("approved", msg)

if __name__ == '__main__':
    unittest.main()
