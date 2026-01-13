#!/usr/bin/env python3
"""
AgentCore Gateway integration test for FAERS Lambda function

This script tests the Lambda function's integration with AgentCore Gateway
by simulating real AgentCore requests and validating responses.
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


def test_agentcore_search_adverse_events():
    """Test AgentCore Gateway request for search_adverse_events_by_drug"""
    try:
        from index import lambda_handler

        # Mock the tool and Athena execution
        with patch("index.get_faers_tool") as mock_get_tool:
            mock_tool = Mock()

            # Mock successful adverse events search
            mock_tool.search_adverse_events_by_drug.return_value = {
                "success": True,
                "tool_name": "search_adverse_events_by_drug",
                "query_parameters": {"drug_name": "trastuzumab", "limit": 50},
                "total_results": 25,
                "results": [
                    {
                        "drug_name": "HERCEPTIN",
                        "active_ingredient": "trastuzumab",
                        "adverse_event": "Cardiomyopathy",
                        "patient_age_group": "65+",
                        "patient_sex": "F",
                        "reporter_country": "US",
                        "outcome": "Hospitalization",
                        "event_count": 15,
                    }
                ],
                "agent_summary": {
                    "total_events": 25,
                    "unique_adverse_events": 8,
                    "top_adverse_events": ["Cardiomyopathy", "Dyspnea", "Fatigue"],
                },
                "insights": [
                    "Found 25 total adverse event reports for trastuzumab",
                    "Most frequently reported adverse event: Cardiomyopathy (15 reports)",
                ],
                "recommendations": [
                    "Review the most frequently reported adverse events for safety assessment",
                    "Consider patient demographics when evaluating risk factors",
                ],
                "timestamp": "2025-01-15T10:30:00Z",
            }

            mock_get_tool.return_value = mock_tool

            # Simulate AgentCore Gateway request (parameters only)
            event = {
                "drug_name": "trastuzumab",
                "limit": 50,
                "severity_filter": "serious",
            }

            context = Mock()
            result = lambda_handler(event, context)

            # Validate response structure
            assert result["statusCode"] == 200
            assert "body" in result
            assert result["headers"]["Content-Type"] == "application/json"

            # Parse and validate response body
            body = json.loads(result["body"])
            assert body["success"] is True
            assert body["tool_name"] == "search_adverse_events_by_drug"
            assert body["total_results"] == 25
            assert len(body["results"]) == 1
            assert "agent_summary" in body
            assert "insights" in body
            assert "recommendations" in body

            # Validate tool was called correctly (drug_name is removed from kwargs to avoid duplicate)
            mock_tool.search_adverse_events_by_drug.assert_called_once_with(
                "trastuzumab", limit=50, severity_filter="serious"
            )

            print("✓ AgentCore search_adverse_events_by_drug integration successful")
            return True

    except Exception as e:
        print(f"✗ AgentCore search_adverse_events_by_drug integration failed: {e}")
        return False


def test_agentcore_health_check():
    """Test AgentCore Gateway request for health_check"""
    try:
        from index import lambda_handler

        with patch("index.get_faers_tool") as mock_get_tool:
            mock_tool = Mock()

            # Mock health check response
            mock_tool.health_check.return_value = {
                "success": True,
                "tool_name": "health_check",
                "health_status": {
                    "initialized": True,
                    "last_check": "2025-01-15T10:30:00Z",
                    "status": "healthy",
                },
                "environment": {
                    "database": "test_faers_database",
                    "workgroup": "test-faers-queries",
                    "data_bucket": "test-faers-data-bucket",
                    "output_location": "s3://test-faers-query-results/",
                },
                "timestamp": "2025-01-15T10:30:00Z",
            }

            mock_get_tool.return_value = mock_tool

            # Empty event for health check
            event = {}
            context = Mock()
            result = lambda_handler(event, context)

            # Validate response
            assert result["statusCode"] == 200
            body = json.loads(result["body"])
            assert body["success"] is True
            assert body["tool_name"] == "health_check"
            assert body["health_status"]["status"] == "healthy"
            assert "environment" in body

            print("✓ AgentCore health_check integration successful")
            return True

    except Exception as e:
        print(f"✗ AgentCore health_check integration failed: {e}")
        return False


def test_agentcore_error_handling():
    """Test AgentCore Gateway error handling"""
    try:
        from index import lambda_handler

        with patch("index.get_faers_tool") as mock_get_tool:
            mock_tool = Mock()

            # Mock tool error
            mock_tool._create_error_response.return_value = {
                "success": False,
                "tool_name": "search_adverse_events_by_drug",
                "error": "Database connection failed",
                "error_category": "ACCESS_DENIED",
                "suggestions": [
                    "Verify IAM permissions for Athena and S3 access",
                    "Check that the Lambda execution role has proper policies",
                ],
                "query_parameters": {"drug_name": ""},
                "timestamp": "2025-01-15T10:30:00Z",
            }

            # Mock search method to raise exception
            mock_tool.search_adverse_events_by_drug.side_effect = Exception(
                "Database connection failed"
            )
            mock_get_tool.return_value = mock_tool

            # Event with missing required parameter
            event = {
                "drug_name": "",  # Empty drug name should cause error
                "limit": 50,
            }

            context = Mock()
            result = lambda_handler(event, context)

            # Should still return 200 with error in body (AgentCore pattern)
            assert result["statusCode"] == 200
            body = json.loads(result["body"])
            assert body["success"] is False
            assert "error" in body
            assert "suggestions" in body

            print("✓ AgentCore error handling integration successful")
            return True

    except Exception as e:
        print(f"✗ AgentCore error handling integration failed: {e}")
        return False


def test_agentcore_unknown_tool():
    """Test AgentCore Gateway with unknown parameters"""
    try:
        from index import lambda_handler

        # Event with unknown parameters
        event = {"unknown_parameter": "value", "another_unknown": 123}

        context = Mock()
        result = lambda_handler(event, context)

        # Should return error response
        assert result["statusCode"] == 500
        body = json.loads(result["body"])
        assert body["success"] is False
        assert "Could not infer tool" in body["error"]
        assert "event_keys" in body

        print("✓ AgentCore unknown tool handling successful")
        return True

    except Exception as e:
        print(f"✗ AgentCore unknown tool handling failed: {e}")
        return False


def test_agentcore_multiple_formats():
    """Test AgentCore Gateway with different event formats"""
    try:
        from index import lambda_handler

        with patch("index.get_faers_tool") as mock_get_tool:
            mock_tool = Mock()
            mock_tool.search_adverse_events_by_drug.return_value = {
                "success": True,
                "tool_name": "search_adverse_events_by_drug",
            }
            mock_get_tool.return_value = mock_tool

            # Test different event formats
            formats = [
                # Direct parameters (AgentCore Gateway style)
                {"drug_name": "trastuzumab", "limit": 50},
                # Function-based action group
                {
                    "function": "search_adverse_events_by_drug",
                    "parameters": [
                        {"name": "drug_name", "value": "trastuzumab"},
                        {"name": "limit", "value": "50"},
                    ],
                },
                # MCP tool invocation
                {
                    "name": "search_adverse_events_by_drug",
                    "arguments": {"drug_name": "trastuzumab", "limit": 50},
                },
            ]

            for i, event in enumerate(formats):
                context = Mock()
                result = lambda_handler(event, context)

                assert result["statusCode"] == 200
                body = json.loads(result["body"])
                assert body["success"] is True

                print(f"✓ Format {i + 1} handled correctly")

            print("✓ AgentCore multiple formats integration successful")
            return True

    except Exception as e:
        print(f"✗ AgentCore multiple formats integration failed: {e}")
        return False


def main():
    """Run all AgentCore integration tests"""
    print("Running FAERS Lambda Function AgentCore Integration Tests")
    print("=" * 60)

    tests = [
        test_agentcore_search_adverse_events,
        test_agentcore_health_check,
        test_agentcore_error_handling,
        test_agentcore_unknown_tool,
        test_agentcore_multiple_formats,
    ]

    passed = 0
    total = len(tests)

    for test in tests:
        if test():
            passed += 1
        print()

    print("=" * 60)
    print(f"Integration tests passed: {passed}/{total}")

    if passed == total:
        print("✓ All AgentCore integration tests passed!")
        print("✓ Lambda function is ready for AgentCore Gateway deployment.")
        return 0
    else:
        print("✗ Some integration tests failed. Please check the implementation.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
