"""
Input Validation & Sanitization Tests.
Verifies regex patterns, boundary values, password complexity, and XSS sanitization.
"""
import unittest
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from utils.validators import (
    validate_email,
    validate_phone,
    validate_password_strength,
    sanitize_text,
    validate_range
)

class TestValidators(unittest.TestCase):
    def test_email_validation(self):
        """TC-VAL-01: Verify RFC-compliant email validation."""
        valid_emails = [
            "client@example.com",
            "rajesh.kumar@sbi.co.in",
            "user123+tag@banking-portal.gov.in"
        ]
        invalid_emails = [
            "plainaddress",
            "@missingusername.com",
            "username@.com",
            "user@domain..com",
            "",
            None
        ]

        for e in valid_emails:
            self.assertTrue(validate_email(e), f"Expected valid: {e}")

        for e in invalid_emails:
            self.assertFalse(validate_email(e), f"Expected invalid: {e}")

    def test_phone_validation(self):
        """TC-VAL-02: Verify 10-digit Indian phone format (6-9 prefix)."""
        valid_phones = ["9876543210", "8123456789", "7000112233", "6999888777"]
        invalid_phones = ["1234567890", "98765", "9876543210123", "abcdefghij", "", None]

        for p in valid_phones:
            self.assertTrue(validate_phone(p), f"Expected valid: {p}")

        for p in invalid_phones:
            self.assertFalse(validate_phone(p), f"Expected invalid: {p}")

    def test_password_strength_validation(self):
        """TC-VAL-03: Verify password complexity requirements."""
        # Minimum 8 chars, 1 uppercase, 1 lowercase, 1 number, 1 special char
        strong_passwords = ["Client@123", "P@ssw0rd2026!", "Secure#Bank99"]
        weak_passwords = [
            "short",              # too short
            "alllowercase123!",   # no uppercase
            "ALLUPPERCASE123!",   # no lowercase
            "NoNumbersHere!@",    # no digit
            "NoSpecialChar1234"   # no special char
        ]

        for p in strong_passwords:
            is_valid, _ = validate_password_strength(p)
            self.assertTrue(is_valid, f"Expected strong: {p}")

        for p in weak_passwords:
            is_valid, _ = validate_password_strength(p)
            self.assertFalse(is_valid, f"Expected weak: {p}")

    def test_xss_text_sanitization(self):
        """TC-VAL-04: Verify malicious HTML and script tags are stripped."""
        dirty_input = "<script>alert('XSS Attack');</script>Hello <b>World</b>"
        cleaned = sanitize_text(dirty_input)
        self.assertNotIn("<script>", cleaned)
        self.assertNotIn("alert", cleaned)
        self.assertIn("Hello World", cleaned)

    def test_range_validation(self):
        """TC-VAL-05: Verify numerical boundary limits."""
        # Interest rate bounds (0.0% to 30.0%)
        self.assertTrue(validate_range(8.5, 0.0, 30.0))
        self.assertFalse(validate_range(-1.0, 0.0, 30.0))
        self.assertFalse(validate_range(35.0, 0.0, 30.0))

        # Tenure months bounds (1 to 360 months)
        self.assertTrue(validate_range(120, 1, 360))
        self.assertFalse(validate_range(0, 1, 360))
        self.assertFalse(validate_range(400, 1, 360))

if __name__ == '__main__':
    unittest.main()
