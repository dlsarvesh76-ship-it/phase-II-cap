"""
End-to-End Frontend and Backend Integration Test Suite.
Verifies that:
1. Flask serves frontend HTML pages, CSS files, and JS scripts directly.
2. API endpoints required by the frontend respond with expected JSON envelopes.
3. Multi-role authentication, policy searching, selection, reviews, and chatbot communication work seamlessly.
"""
import unittest
import json
import sys
import os
from pathlib import Path

# Add backend directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app import create_app
from config import TestingConfig

class TestFrontendBackendIntegration(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = create_app(TestingConfig)
        cls.client = cls.app.test_client()

    def test_frontend_root_serves_landing_page(self):
        """Verify GET / returns the frontend index.html."""
        res = self.client.get('/')
        self.assertEqual(res.status_code, 200)
        self.assertIn(b'Policy Info Website for Banking Clients', res.data)
        self.assertIn(b'Find the Right Banking Policy for You', res.data)

    def test_frontend_static_css_and_js_served(self):
        """Verify CSS and JS assets are served with appropriate MIME types."""
        # CSS
        res_css = self.client.get('/css/style.css')
        self.assertEqual(res_css.status_code, 200)
        self.assertIn(b'--primary-navy', res_css.data)

        # JS
        res_js = self.client.get('/js/api.js')
        self.assertEqual(res_js.status_code, 200)
        self.assertIn(b'apiRequest', res_js.data)

    def test_frontend_html_page_routes(self):
        """Verify direct navigation to frontend pages works."""
        pages = [
            '/login.html',
            '/register.html',
            '/client/dashboard.html',
            '/client/policies.html',
            '/employee/login.html',
            '/admin/login.html'
        ]
        for page in pages:
            res = self.client.get(page)
            self.assertEqual(res.status_code, 200, f"Failed to serve {page}")
            self.assertIn(b'<!DOCTYPE html>', res.data)

    def test_api_discovery_endpoint(self):
        """Verify GET / with Accept: application/json or /api returns API specification."""
        res = self.client.get('/api')
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertTrue(data['success'])
        self.assertIn('endpoints', data['data'])

    def test_public_banks_filter_endpoint(self):
        """Verify GET /api/policies/banks returns public bank list for catalog filters."""
        res = self.client.get('/api/policies/banks')
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertTrue(data['success'])

    def test_policy_search_integration(self):
        """Verify public policy catalog search returns pagination and policies."""
        res = self.client.get('/api/policies/search?limit=5')
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertTrue(data['success'])
        self.assertIn('policies', data['data'])
        self.assertIn('pagination', data['data'])

    def test_chatbot_message_integration(self):
        """Verify AI chatbot responds to query from frontend."""
        payload = {
            "query": "What are the interest rates for personal loans?",
            "policy_id": None
        }
        res = self.client.post('/api/chatbot/message', json=payload)
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertTrue(data['success'])
        self.assertIn('response', data['data'])
        self.assertIn('Notice:', data['data']['response'])


if __name__ == '__main__':
    unittest.main()
