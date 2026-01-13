#!/usr/bin/env python3
"""
Integration test for drug safety profile analysis with AgentCore Gateway

This script tests the safety profile functionality through the AgentCore Gateway
to ensure it works correctly in the full integration scenario.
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


def test_safety_profile_agentcore_integration():
    """Test safety profile analysis through AgentCore Gateway"""
    try:
        from index import lambda_handler

        # Mock Athena query results for comprehensive safety profile
        mock_severity_results = [
            {"adverse_event": "Cardiomyopathy", "outcome": "HO", "event_count": "25"},
            {"adverse_event": "Dyspnea", "outcome": "DE", "event_count": "10"},
            {"adverse_event": "Fatigue", "outcome": "OT", "event_count": "15"},
        ]

        mock_frequency_results = [
            {"outcome": "HO", "outcome_count": "40"},
            {"outcome": "DE", "outcome_count": "10"},
            {"outcome": "OT", "outcome_count": "30"},
        ]

        mock_demographic_results = [
            {
                "age_grp": "65+",
                "sex": "F",
                "reporter_country": "US",
                "report_count": "50",
            },
            {
                "age_grp": "45-64",
                "sex": "M",
                "reporter_country": "US",
                "report_count": "30",
            },
        ]

        mock_temporal_results = [
            {"year": "2023", "quarter": "Q1", "report_count": "20"},
            {"year": "2023", "quarter": "Q2", "report_count": "25"},
            {"year": "2024", "quarter": "Q1", "report_count": "35"},
        ]

        with patch("index.get_faers_tool") as mock_get_tool:
            # Import and create a real tool instance
            from index import FAERSSearchTool

            with (
                patch("index.athena_client"),
                patch("index.s3_client"),
                patch("index.glue_client"),
            ):
                real_tool = FAERSSearchTool()

                # Mock the Athena query execution to return our test data
                def mock_execute_query(query):
                    if "outc_cod" in query and "GROUP BY r.pt, o.outc_cod" in query:
                        return mock_severity_results
                    elif "GROUP BY o.outc_cod" in query:
                        return mock_frequency_results
                    elif (
                        "GROUP BY demo.age_grp, demo.sex, demo.reporter_country"
                        in query
                    ):
                        return mock_demographic_results
                    elif "GROUP BY demo.year, demo.quarter" in query:
                        return mock_temporal_results
                    else:
                        return []

                real_tool._execute_athena_query = mock_execute_query
                mock_get_tool.return_value = real_tool

            # Simulate AgentCore Gateway request for safety profile
            event = {
                "drug_name": "trastuzumab",
                "comparison_period": "2years",
                "include_demographics": True,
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
            assert body["tool_name"] == "get_drug_safety_profile"
            assert body["drug_name"] == "trastuzumab"
            assert "safety_profile" in body

            # Validate safety profile structure
            safety_profile = body["safety_profile"]
            assert "drug_name" in safety_profile
            assert "analysis_period" in safety_profile
            assert "adverse_events_by_severity" in safety_profile
            assert "frequency_and_outcomes" in safety_profile
            assert "demographic_breakdown" in safety_profile
            assert "temporal_trends" in safety_profile
            assert "statistical_analysis" in safety_profile
            assert "summary" in safety_profile
            assert "insights" in safety_profile
            assert "recommendations" in safety_profile

            # Validate specific analysis components
            severity_analysis = safety_profile["adverse_events_by_severity"]
            assert "total_events" in severity_analysis
            assert "severity_breakdown" in severity_analysis

            frequency_analysis = safety_profile["frequency_and_outcomes"]
            assert "total_reports" in frequency_analysis
            assert "outcome_distribution" in frequency_analysis

            demographic_analysis = safety_profile["demographic_breakdown"]
            assert "total_reports" in demographic_analysis
            assert "breakdown" in demographic_analysis

            temporal_analysis = safety_profile["temporal_trends"]
            assert "quarterly_trends" in temporal_analysis
            assert "yearly_trends" in temporal_analysis

            statistical_analysis = safety_profile["statistical_analysis"]
            assert (
                "risk_metrics" in statistical_analysis
                or "error" in statistical_analysis
            )

            # Validate agent-friendly outputs
            assert "agent_summary" in body
            assert "insights" in body
            assert "recommendations" in body
            assert isinstance(body["insights"], list)
            assert isinstance(body["recommendations"], list)
            assert len(body["insights"]) > 0
            assert len(body["recommendations"]) > 0

            print("✓ Safety profile AgentCore Gateway integration successful")
            return True

    except Exception as e:
        print(f"✗ Safety profile AgentCore Gateway integration failed: {e}")
        import traceback

        traceback.print_exc()
        return False


def test_safety_profile_parameter_inference():
    """Test that safety profile parameters are correctly inferred"""
    try:
        from index import infer_tool_from_parameters

        # Test cases for safety profile parameter inference
        test_cases = [
            # Basic safety profile request
            (
                {"drug_name": "trastuzumab", "comparison_period": "2years"},
                "get_drug_safety_profile",
            ),
            # Safety profile with demographics
            (
                {"drug_name": "herceptin", "include_demographics": True},
                "get_drug_safety_profile",
            ),
            # Safety profile with all parameters
            (
                {
                    "drug_name": "trastuzumab",
                    "comparison_period": "5years",
                    "include_demographics": True,
                },
                "get_drug_safety_profile",
            ),
        ]

        for event, expected_tool in test_cases:
            result = infer_tool_from_parameters(event)
            if result != expected_tool:
                print(
                    f"✗ Parameter inference failed for {event}: expected {expected_tool}, got {result}"
                )
                return False

        print("✓ Safety profile parameter inference working correctly")
        return True

    except Exception as e:
        print(f"✗ Safety profile parameter inference test failed: {e}")
        return False


def test_safety_profile_error_scenarios():
    """Test safety profile error handling scenarios"""
    try:
        from index import lambda_handler

        with patch("index.get_faers_tool") as mock_get_tool:
            # Import and create a real tool instance
            from index import FAERSSearchTool

            with (
                patch("index.athena_client"),
                patch("index.s3_client"),
                patch("index.glue_client"),
            ):
                real_tool = FAERSSearchTool()

                # Test scenario 1: No data found
                real_tool._execute_athena_query = Mock(return_value=[])
                mock_get_tool.return_value = real_tool

            event = {"drug_name": "nonexistent_drug", "comparison_period": "1year"}

            context = Mock()
            result = lambda_handler(event, context)

            # Should still return 200 with structured response
            assert result["statusCode"] == 200
            body = json.loads(result["body"])
            assert (
                body["success"] is True
            )  # Tool executes successfully even with no data
            assert "safety_profile" in body

            # Verify that no data scenario is handled properly
            safety_profile = body["safety_profile"]
            assert safety_profile["adverse_events_by_severity"]["total_events"] == 0

            # Test scenario 2: Database error
            real_tool._execute_athena_query.side_effect = Exception(
                "Database connection failed"
            )

            result = lambda_handler(event, context)

            # Should return success with error details in the analysis components
            assert result["statusCode"] == 200  # AgentCore pattern
            body = json.loads(result["body"])
            assert (
                body["success"] is True
            )  # Tool executes but with errors in components
            assert "safety_profile" in body

            # Check that error details are captured in the analysis components
            safety_profile = body["safety_profile"]
            assert "error" in safety_profile["adverse_events_by_severity"]
            assert "error" in safety_profile["frequency_and_outcomes"]

            print("✓ Safety profile error scenarios handled correctly")
            return True

    except Exception as e:
        print(f"✗ Safety profile error scenarios test failed: {e}")
        return False


def test_safety_profile_different_periods():
    """Test safety profile with different comparison periods"""
    try:
        from index import lambda_handler

        with patch("index.get_faers_tool") as mock_get_tool:
            # Import and create a real tool instance
            from index import FAERSSearchTool

            with (
                patch("index.athena_client"),
                patch("index.s3_client"),
                patch("index.glue_client"),
            ):
                real_tool = FAERSSearchTool()

                # Mock minimal data for different periods
                real_tool._execute_athena_query = Mock(
                    return_value=[
                        {
                            "adverse_event": "Test Event",
                            "outcome": "HO",
                            "event_count": "5",
                        }
                    ]
                )
                mock_get_tool.return_value = real_tool

            # Test different comparison periods
            periods = ["1year", "2years", "5years", "all"]

            for period in periods:
                event = {"drug_name": "test_drug", "comparison_period": period}

                context = Mock()
                result = lambda_handler(event, context)

                assert result["statusCode"] == 200
                body = json.loads(result["body"])
                assert body["success"] is True
                assert body["safety_profile"]["analysis_period"] == period

                print(f"✓ Period '{period}' handled correctly")

            print("✓ Safety profile different periods test successful")
            return True

    except Exception as e:
        print(f"✗ Safety profile different periods test failed: {e}")
        return False


def main():
    """Run all safety profile integration tests"""
    print("Running FAERS Safety Profile AgentCore Integration Tests")
    print("=" * 65)

    tests = [
        test_safety_profile_agentcore_integration,
        test_safety_profile_parameter_inference,
        test_safety_profile_error_scenarios,
        test_safety_profile_different_periods,
    ]

    passed = 0
    total = len(tests)

    for test in tests:
        if test():
            passed += 1
        print()

    print("=" * 65)
    print(f"Safety profile integration tests passed: {passed}/{total}")

    if passed == total:
        print("✓ All safety profile integration tests passed!")
        print("✓ Drug safety profile analysis is ready for production use.")
        return 0
    else:
        print("✗ Some integration tests failed. Please check the implementation.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
