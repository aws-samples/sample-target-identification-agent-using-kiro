#!/usr/bin/env python3
"""
Basic structure test for FAERS Lambda function

This script performs basic validation of the Lambda function structure
without external dependencies like pytest.
"""

import os
import sys
import json
from unittest.mock import Mock, patch

# Set up test environment variables
os.environ.update(
    {
        "LOG_LEVEL": "INFO",
        "FAERS_DATABASE_NAME": "test_faers_database",
        "FAERS_DATA_BUCKET": "test-faers-data-bucket",
        "ATHENA_WORKGROUP": "test-faers-queries",
        "ATHENA_OUTPUT_LOCATION": "s3://test-faers-query-results/",
        "REQUEST_TIMEOUT": "30",
        "MAX_RETRIES": "2",
    }
)


def test_imports():
    """Test that all required modules can be imported"""
    try:
        # Test importing main classes and functions
        import index

        # Verify key components exist
        assert hasattr(index, "FAERSSearchTool")
        assert hasattr(index, "lambda_handler")
        assert hasattr(index, "infer_tool_from_parameters")
        assert hasattr(index, "parse_event_for_tool_invocation")
        assert hasattr(index, "route_tool_call")
        assert hasattr(index, "get_faers_tool")

        print("✓ All imports successful")
        return True
    except ImportError as e:
        print(f"✗ Import error: {e}")
        return False


def test_tool_initialization():
    """Test basic tool initialization"""
    try:
        from index import FAERSSearchTool

        # Mock AWS clients to avoid actual AWS calls
        with (
            patch("index.athena_client"),
            patch("index.s3_client"),
            patch("index.glue_client"),
        ):
            tool = FAERSSearchTool()

            # Check basic attributes
            assert hasattr(tool, "database")
            assert hasattr(tool, "workgroup")
            assert hasattr(tool, "output_location")
            assert hasattr(tool, "_health_status")

            # Check methods exist
            assert callable(getattr(tool, "search_adverse_events_by_drug"))
            assert callable(getattr(tool, "get_drug_safety_profile"))
            assert callable(getattr(tool, "search_patient_risk_factors"))
            assert callable(getattr(tool, "compare_drug_safety_profiles"))
            assert callable(getattr(tool, "get_adverse_event_timeline"))
            assert callable(getattr(tool, "health_check"))

            print("✓ Tool initialization successful")
            return True

    except Exception as e:
        print(f"✗ Tool initialization failed: {e}")
        return False


def test_parameter_inference():
    """Test parameter inference logic"""
    try:
        import index

        # Test cases
        test_cases = [
            (
                {"drug_name": "trastuzumab", "limit": 50},
                "search_adverse_events_by_drug",
            ),
            (
                {"drug_name": "trastuzumab", "comparison_period": "2years"},
                "get_drug_safety_profile",
            ),
            ({"filters": {"age_group": "elderly"}}, "search_patient_risk_factors"),
            ({"drug_names": ["drug1", "drug2"]}, "compare_drug_safety_profiles"),
            (
                {"drug_name": "trastuzumab", "time_granularity": "quarter"},
                "get_adverse_event_timeline",
            ),
            ({}, "health_check"),
        ]

        for event, expected_tool in test_cases:
            result = index.infer_tool_from_parameters(event)
            if result != expected_tool:
                print(
                    f"✗ Parameter inference failed for {event}: expected {expected_tool}, got {result}"
                )
                return False

        print("✓ Parameter inference working correctly")
        return True

    except Exception as e:
        print(f"✗ Parameter inference test failed: {e}")
        return False


def test_event_parsing():
    """Test event parsing for different formats"""
    try:
        import index

        # Test function-based format
        event1 = {
            "function": "search_adverse_events_by_drug",
            "parameters": [
                {"name": "drug_name", "value": "trastuzumab"},
                {"name": "limit", "value": "50"},
            ],
        }

        tool_name, parameters = index.parse_event_for_tool_invocation(event1)
        assert tool_name == "search_adverse_events_by_drug"
        assert parameters["drug_name"] == "trastuzumab"
        assert parameters["limit"] == "50"

        # Test MCP format
        event2 = {
            "name": "search_adverse_events_by_drug",
            "arguments": {"drug_name": "trastuzumab", "limit": 50},
        }

        tool_name, parameters = index.parse_event_for_tool_invocation(event2)
        assert tool_name == "search_adverse_events_by_drug"
        assert parameters["drug_name"] == "trastuzumab"
        assert parameters["limit"] == 50

        print("✓ Event parsing working correctly")
        return True

    except Exception as e:
        print(f"✗ Event parsing test failed: {e}")
        return False


def test_lambda_handler_structure():
    """Test Lambda handler basic structure"""
    try:
        import index

        # Mock the tool to avoid AWS calls
        with patch("index.get_faers_tool") as mock_get_tool:
            mock_tool = Mock()
            mock_tool.search_adverse_events_by_drug.return_value = {
                "success": True,
                "tool_name": "search_adverse_events_by_drug",
            }
            mock_get_tool.return_value = mock_tool

            # Test event
            event = {"drug_name": "trastuzumab", "limit": 50}
            context = Mock()

            result = index.lambda_handler(event, context)

            # Check response structure
            assert "statusCode" in result
            assert "body" in result
            assert "headers" in result

            # Check response content
            body = json.loads(result["body"])
            assert "success" in body

            print("✓ Lambda handler structure correct")
            return True

    except Exception as e:
        print(f"✗ Lambda handler test failed: {e}")
        return False


def test_error_handling():
    """Test error handling and response formatting"""
    try:
        from index import FAERSSearchTool

        with (
            patch("index.athena_client"),
            patch("index.s3_client"),
            patch("index.glue_client"),
        ):
            tool = FAERSSearchTool()

            # Test error response creation
            error_response = tool._create_error_response(
                "test_tool", "Test error message", query_parameters={"test": "param"}
            )

            # Check error response structure
            assert error_response["success"] is False
            assert error_response["tool_name"] == "test_tool"
            assert error_response["error"] == "Test error message"
            assert "error_category" in error_response
            assert "suggestions" in error_response
            assert "timestamp" in error_response

            print("✓ Error handling working correctly")
            return True

    except Exception as e:
        print(f"✗ Error handling test failed: {e}")
        return False


def main():
    """Run all basic structure tests"""
    print("Running FAERS Lambda Function Structure Tests")
    print("=" * 50)

    tests = [
        test_imports,
        test_tool_initialization,
        test_parameter_inference,
        test_event_parsing,
        test_lambda_handler_structure,
        test_error_handling,
    ]

    passed = 0
    total = len(tests)

    for test in tests:
        if test():
            passed += 1
        print()

    print("=" * 50)
    print(f"Tests passed: {passed}/{total}")

    if passed == total:
        print("✓ All tests passed! Lambda function structure is correct.")
        return 0
    else:
        print("✗ Some tests failed. Please check the implementation.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
