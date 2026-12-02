"""
Master Automated Test Runner.
Executes all unit, integration, validation, chatbot compliance, and security RBAC test cases.
Outputs structured executive summary.
"""
import unittest
import sys
import time
from pathlib import Path

# Add backend to sys.path
BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

# Import test cases
from tests.test_auth import TestAuthSecurity
from tests.test_validators import TestValidators
from tests.test_policy_selection import TestPolicySelection
from tests.test_chatbot import TestChatbotEngine
from tests.test_security_rbac import TestSecurityAndRBAC
from tests.test_client import TestClientService
from tests.test_employee import TestEmployeeService
from tests.test_admin import TestAdminService
from tests.test_policy import TestPolicyService
from tests.test_rating import TestRatingService
from tests.test_review import TestReviewService
from tests.test_frontend_backend_integration import TestFrontendBackendIntegration


def run_suite():
    print("=" * 70)
    print(" POLICY INFO WEBSITE FOR BANKING CLIENTS - TEST SUITE RUNNER")
    print("=" * 70)

    loader = unittest.TestLoader()
    suite = unittest.TestSuite()

    # Core Security & Authentication
    suite.addTests(loader.loadTestsFromTestCase(TestAuthSecurity))
    suite.addTests(loader.loadTestsFromTestCase(TestSecurityAndRBAC))
    suite.addTests(loader.loadTestsFromTestCase(TestValidators))

    # Domain Services
    suite.addTests(loader.loadTestsFromTestCase(TestClientService))
    suite.addTests(loader.loadTestsFromTestCase(TestEmployeeService))
    suite.addTests(loader.loadTestsFromTestCase(TestAdminService))
    suite.addTests(loader.loadTestsFromTestCase(TestPolicyService))
    suite.addTests(loader.loadTestsFromTestCase(TestPolicySelection))
    suite.addTests(loader.loadTestsFromTestCase(TestRatingService))
    suite.addTests(loader.loadTestsFromTestCase(TestReviewService))
    suite.addTests(loader.loadTestsFromTestCase(TestChatbotEngine))

    # Full Frontend-Backend End-to-End Integration
    suite.addTests(loader.loadTestsFromTestCase(TestFrontendBackendIntegration))

    start_time = time.time()
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    elapsed = time.time() - start_time

    print("\n" + "=" * 70)
    print(" TEST EXECUTION SUMMARY REPORT")
    print("=" * 70)
    print(f" Total Tests Executed : {result.testsRun}")
    print(f" Total Passed         : {result.testsRun - len(result.failures) - len(result.errors)}")
    print(f" Total Failures       : {len(result.failures)}")
    print(f" Total Errors         : {len(result.errors)}")
    print(f" Execution Duration   : {elapsed:.3f} seconds")
    print("=" * 70)

    if result.wasSuccessful():
        print(" >>> ALL SOFTWARE SYSTEM & SECURITY TESTS COMPLETED SUCCESSFULLY! <<<")
        return 0
    else:
        print(" >>> TEST SUITE REPORTED DEFECTS OR FAILURES <<<")
        return 1

if __name__ == '__main__':
    exit_code = run_suite()
    sys.exit(exit_code)
