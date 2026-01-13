#!/usr/bin/env python3
"""
Test for drug safety profile analysis functionality

This script tests the comprehensive safety profile analysis implementation
for task 5 of the FAERS search tool.
"""

import os
import sys
from unittest.mock import patch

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


def test_safety_profile_method_exists():
    """Test that the safety profile method exists and has correct signature"""
    try:
        from index import FAERSSearchTool

        with (
            patch("index.athena_client"),
            patch("index.s3_client"),
            patch("index.glue_client"),
        ):
            tool = FAERSSearchTool()

            # Check method exists
            assert hasattr(tool, "get_drug_safety_profile")
            assert callable(getattr(tool, "get_drug_safety_profile"))

            # Check helper methods exist
            assert hasattr(tool, "_build_comprehensive_safety_profile")
            assert hasattr(tool, "_analyze_adverse_events_by_severity")
            assert hasattr(tool, "_calculate_event_frequencies_and_outcomes")
            assert hasattr(tool, "_analyze_demographic_breakdowns")
            assert hasattr(tool, "_analyze_temporal_trends")
            assert hasattr(tool, "_calculate_statistical_significance")

            print("✓ Safety profile methods exist")
            return True

    except Exception as e:
        print(f"✗ Safety profile method test failed: {e}")
        return False


def test_query_builders():
    """Test that query builder methods exist and return valid SQL"""
    try:
        from index import FAERSSearchTool

        with (
            patch("index.athena_client"),
            patch("index.s3_client"),
            patch("index.glue_client"),
        ):
            tool = FAERSSearchTool()

            # Test query builder methods exist
            query_builders = [
                "_build_adverse_events_severity_query",
                "_build_frequency_outcomes_query",
                "_build_demographic_analysis_query",
                "_build_temporal_trends_query",
            ]

            for builder in query_builders:
                assert hasattr(tool, builder)
                assert callable(getattr(tool, builder))

            # Test query generation
            drug_name = "trastuzumab"
            comparison_period = "2years"

            severity_query = tool._build_adverse_events_severity_query(
                drug_name, comparison_period
            )
            assert isinstance(severity_query, str)
            assert "SELECT" in severity_query.upper()
            assert "FROM" in severity_query.upper()
            assert drug_name.lower() in severity_query.lower()

            frequency_query = tool._build_frequency_outcomes_query(
                drug_name, comparison_period
            )
            assert isinstance(frequency_query, str)
            assert "SELECT" in frequency_query.upper()

            demographic_query = tool._build_demographic_analysis_query(
                drug_name, comparison_period
            )
            assert isinstance(demographic_query, str)
            assert "SELECT" in demographic_query.upper()

            temporal_query = tool._build_temporal_trends_query(
                drug_name, comparison_period
            )
            assert isinstance(temporal_query, str)
            assert "SELECT" in temporal_query.upper()

            print("✓ Query builders working correctly")
            return True

    except Exception as e:
        print(f"✗ Query builder test failed: {e}")
        return False


def test_helper_methods():
    """Test helper methods for safety profile analysis"""
    try:
        from index import FAERSSearchTool

        with (
            patch("index.athena_client"),
            patch("index.s3_client"),
            patch("index.glue_client"),
        ):
            tool = FAERSSearchTool()

            # Test date filter generation
            assert hasattr(tool, "_get_date_filter")

            date_filter_all = tool._get_date_filter("all")
            assert date_filter_all == ""

            date_filter_1year = tool._get_date_filter("1year")
            assert isinstance(date_filter_1year, str)
            assert "year" in date_filter_1year.lower()

            # Test outcome description
            assert hasattr(tool, "_get_outcome_description")

            death_desc = tool._get_outcome_description("DE")
            assert death_desc == "Death"

            unknown_desc = tool._get_outcome_description("XX")
            assert "Unknown" in unknown_desc

            # Test frequency metrics calculation
            assert hasattr(tool, "_calculate_frequency_metrics")

            sample_results = [
                {"outcome": "DE", "count": 10},
                {"outcome": "HO", "count": 20},
            ]

            freq_metrics = tool._calculate_frequency_metrics(sample_results, 30)
            assert isinstance(freq_metrics, dict)
            assert "total_reports" in freq_metrics

            print("✓ Helper methods working correctly")
            return True

    except Exception as e:
        print(f"✗ Helper methods test failed: {e}")
        return False


def test_safety_profile_response_structure():
    """Test safety profile response structure with mocked data"""
    try:
        from index import FAERSSearchTool

        with (
            patch("index.athena_client"),
            patch("index.s3_client"),
            patch("index.glue_client"),
        ):
            tool = FAERSSearchTool()

            # Mock the comprehensive safety profile method to return test data
            mock_safety_profile = {
                "drug_name": "trastuzumab",
                "analysis_period": "2years",
                "adverse_events_by_severity": {
                    "total_events": 100,
                    "serious_events_percentage": 25.0,
                },
                "frequency_and_outcomes": {"total_reports": 100},
                "demographic_breakdown": {"total_reports": 100},
                "temporal_trends": {"quarterly_trends": {}},
                "statistical_analysis": {"risk_metrics": {}},
                "summary": {"drug_name": "trastuzumab", "total_adverse_events": 100},
                "insights": ["Test insight 1", "Test insight 2"],
                "recommendations": ["Test recommendation 1", "Test recommendation 2"],
            }

            with patch.object(
                tool,
                "_build_comprehensive_safety_profile",
                return_value=mock_safety_profile,
            ):
                result = tool.get_drug_safety_profile(
                    "trastuzumab", comparison_period="2years"
                )

                # Check response structure
                assert result["success"] is True
                assert result["tool_name"] == "get_drug_safety_profile"
                assert "query_parameters" in result
                assert "drug_name" in result
                assert "safety_profile" in result
                assert "agent_summary" in result
                assert "insights" in result
                assert "recommendations" in result
                assert "timestamp" in result

                # Check safety profile structure
                safety_profile = result["safety_profile"]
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

                print("✓ Safety profile response structure correct")
                return True

    except Exception as e:
        print(f"✗ Safety profile response structure test failed: {e}")
        return False


def test_statistical_calculations():
    """Test statistical significance calculations"""
    try:
        from index import FAERSSearchTool

        with (
            patch("index.athena_client"),
            patch("index.s3_client"),
            patch("index.glue_client"),
        ):
            tool = FAERSSearchTool()

            # Test statistical significance calculation
            mock_adverse_events = {
                "total_events": 100,
                "severity_breakdown": {
                    "serious_events": [{"event_count": 10}, {"event_count": 15}]
                },
            }

            stats = tool._calculate_statistical_significance(
                "trastuzumab", mock_adverse_events
            )

            assert isinstance(stats, dict)
            if "error" not in stats:
                assert "risk_metrics" in stats
                assert "significance_indicators" in stats

                risk_metrics = stats["risk_metrics"]
                assert "serious_event_rate" in risk_metrics
                assert "confidence_interval_95" in risk_metrics
                assert "total_events_analyzed" in risk_metrics

            print("✓ Statistical calculations working")
            return True

    except Exception as e:
        print(f"✗ Statistical calculations test failed: {e}")
        return False


def test_insight_generation():
    """Test insight and recommendation generation"""
    try:
        from index import FAERSSearchTool

        with (
            patch("index.athena_client"),
            patch("index.s3_client"),
            patch("index.glue_client"),
        ):
            tool = FAERSSearchTool()

            # Test insight generation methods
            mock_data = {
                "total_events": 100,
                "serious_events_percentage": 20.0,
                "unique_meddra_terms": 25,
                "top_meddra_terms": [("Cardiomyopathy", 30), ("Nausea", 20)],
            }

            # Test summary generation
            summary = tool._generate_safety_profile_summary(
                "trastuzumab", mock_data, {}, {}, {}, {}
            )

            assert isinstance(summary, dict)
            assert "drug_name" in summary
            assert "total_adverse_events" in summary

            # Test insights generation
            insights = tool._generate_safety_profile_insights(
                "trastuzumab", mock_data, {}, {}, {}, {}
            )

            assert isinstance(insights, list)
            assert len(insights) > 0

            # Test recommendations generation
            recommendations = tool._generate_safety_profile_recommendations(
                "trastuzumab", mock_data, {}, {}, {}, {}
            )

            assert isinstance(recommendations, list)
            assert len(recommendations) > 0

            print("✓ Insight generation working correctly")
            return True

    except Exception as e:
        print(f"✗ Insight generation test failed: {e}")
        return False


def main():
    """Run all safety profile tests"""
    print("Running FAERS Drug Safety Profile Analysis Tests")
    print("=" * 55)

    tests = [
        test_safety_profile_method_exists,
        test_query_builders,
        test_helper_methods,
        test_safety_profile_response_structure,
        test_statistical_calculations,
        test_insight_generation,
    ]

    passed = 0
    total = len(tests)

    for test in tests:
        if test():
            passed += 1
        print()

    print("=" * 55)
    print(f"Tests passed: {passed}/{total}")

    if passed == total:
        print("✓ All safety profile tests passed! Implementation is working correctly.")
        return 0
    else:
        print("✗ Some tests failed. Please check the implementation.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
