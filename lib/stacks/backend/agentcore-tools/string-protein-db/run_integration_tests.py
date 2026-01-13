#!/usr/bin/env python3
"""
Script to run STRING API integration tests

This script runs integration tests that make actual HTTP requests to the STRING API.
Use this to verify that the tool works with the real STRING database.

Usage:
    python run_integration_tests.py
    
    # Or run specific test classes:
    python -m pytest test_integration.py::TestStringAPIIntegration -v
    python -m pytest test_integration.py::TestLambdaHandlerIntegration -v
"""

import sys
from test_integration import run_integration_tests


def main():
    """Main function to run integration tests with proper setup"""

    print("STRING Protein Database Tool - Integration Tests")
    print("=" * 50)

    # Check if we should skip integration tests
    if "--skip-integration" in sys.argv:
        print("⏭️  Skipping integration tests (--skip-integration flag)")
        return True

    # Check for internet connectivity
    print("🌐 Checking internet connectivity...")
    try:
        import requests
        response = requests.get("https://httpbin.org/status/200", timeout=5)
        if response.status_code != 200:
            print("❌ No internet connectivity - skipping integration tests")
            return True
    except Exception as e:
        print(f"❌ Internet connectivity check failed: {e}")
        print("   Skipping integration tests")
        return True

    print("✅ Internet connectivity confirmed")

    # Check STRING API availability
    print("🔍 Checking STRING API availability...")
    try:
        import requests
        response = requests.get("https://string-db.org", timeout=10)
        if response.status_code != 200:
            print(f"❌ STRING API returned status {response.status_code}")
            print("   Skipping integration tests")
            return True
    except Exception as e:
        print(f"❌ STRING API check failed: {e}")
        print("   Skipping integration tests")
        return True

    print("✅ STRING API is available")
    print()

    # Run the integration tests
    success = run_integration_tests()

    if success:
        print("\n🎉 All integration tests completed successfully!")
        return True
    else:
        print("\n❌ Some integration tests failed")
        print("   This could be due to:")
        print("   - STRING API being temporarily unavailable")
        print("   - Rate limiting from the STRING API")
        print("   - Changes in the STRING API response format")
        print("   - Network connectivity issues")
        return False


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
