"""
Test suite for FAERS Lambda function structure and core functionality

This test suite validates the core Lambda function structure, initialization,
health checks, and AgentCore Gateway integration patterns.
"""

import json
import os
import pytest
from unittest.mock import Mock, patch
from moto import mock_athena, mock_s3, mock_glue
import boto3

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

# Import after setting environment variables
from index import (
    FAERSSearchTool,
    lambda_handler,
    infer_tool_from_parameters,
    parse_event_for_tool_invocation,
    route_tool_call,
)


class TestFAERSSearchToolInitialization:
    """Test FAERS tool initialization and health checks"""

    @mock_athena
    @mock_s3
    @mock_glue
    def test_tool_initialization_success(self):
        """Test successful tool initialization"""
        # Create mock AWS resources
        s3_client = boto3.client("s3", region_name="us-east-1")
        s3_client.create_bucket(Bucket="test-faers-data-bucket")
        s3_client.create_bucket(Bucket="test-faers-query-results")

        athena_client = boto3.client("athena", region_name="us-east-1")
        athena_client.create_work_group(
            Name="test-faers-queries", Description="Test workgroup"
        )

        glue_client = boto3.client("glue", region_name="us-east-1")
        glue_client.create_database(
            DatabaseInput={
                "Name": "test_faers_database",
                "Description": "Test database",
            }
        )

        # Initialize tool
        tool = FAERSSearchTool()

        # Verify initialization
        assert tool.database == "test_faers_database"
        assert tool.workgroup == "test-faers-queries"
        assert tool.output_location == "s3://test-faers-query-results/"
        assert tool._health_status["initialized"] is True

    def test_tool_initialization_with_missing_resources(self):
        """Test tool initialization with missing AWS resources"""
        # This should not raise an exception but should log warnings
        tool = FAERSSearchTool()

        # Tool should still be created but with degraded health status
        assert tool is not None
        assert tool._health_status["initialized"] is False

    @mock_athena
    def test_health_check_success(self):
        """Test successful health check"""
        athena_client = boto3.client("athena", region_name="us-east-1")
        athena_client.create_work_group(
            Name="test-faers-queries", Description="Test workgroup"
        )

        tool = FAERSSearchTool()
        result = tool.health_check()

        assert result["success"] is True
        assert result["tool_name"] == "health_check"
        assert "health_status" in result
        assert "environment" in result
        assert "timestamp" in result

    def test_health_check_failure(self):
        """Test health check with AWS service failures"""
        tool = FAERSSearchTool()

        # Mock Athena client to raise exception
        with patch.object(
            tool.athena_client, "list_work_groups", side_effect=Exception("AWS Error")
        ):
            result = tool.health_check()

            assert result["success"] is False
            assert result["tool_name"] == "health_check"
            assert "error" in result
            assert tool._health_status["status"] == "unhealthy"


class TestParameterInference:
    """Test tool parameter inference from AgentCore Gateway events"""

    def test_infer_search_adverse_events_by_drug(self):
        """Test inference of search_adverse_events_by_drug tool"""
        event = {"drug_name": "trastuzumab", "limit": 50, "severity_filter": "serious"}

        tool_name = infer_tool_from_parameters(event)
        assert tool_name == "search_adverse_events_by_drug"

    def test_infer_get_drug_safety_profile(self):
        """Test inference of get_drug_safety_profile tool"""
        event = {
            "drug_name": "trastuzumab",
            "comparison_period": "2years",
            "include_demographics": True,
        }

        tool_name = infer_tool_from_parameters(event)
        assert tool_name == "get_drug_safety_profile"

    def test_infer_search_patient_risk_factors(self):
        """Test inference of search_patient_risk_factors tool"""
        event = {"filters": {"age_group": "elderly", "sex": "F"}, "limit": 100}

        tool_name = infer_tool_from_parameters(event)
        assert tool_name == "search_patient_risk_factors"

    def test_infer_compare_drug_safety_profiles(self):
        """Test inference of compare_drug_safety_profiles tool"""
        event = {
            "drug_names": ["trastuzumab", "pertuzumab"],
            "comparison_metrics": ["cardiotoxicity", "efficacy"],
        }

        tool_name = infer_tool_from_parameters(event)
        assert tool_name == "compare_drug_safety_profiles"

    def test_infer_get_adverse_event_timeline(self):
        """Test inference of get_adverse_event_timeline tool"""
        event = {
            "drug_name": "trastuzumab",
            "time_granularity": "quarter",
            "event_types": ["cardiotoxicity"],
        }

        tool_name = infer_tool_from_parameters(event)
        assert tool_name == "get_adverse_event_timeline"

    def test_infer_health_check(self):
        """Test inference of health_check tool"""
        event = {}

        tool_name = infer_tool_from_parameters(event)
        assert tool_name == "health_check"

    def test_infer_unknown_tool(self):
        """Test inference with unknown parameters"""
        event = {"unknown_param": "value", "another_param": 123}

        tool_name = infer_tool_from_parameters(event)
        assert tool_name is None


class TestEventParsing:
    """Test event parsing for different AgentCore Gateway formats"""

    def test_parse_function_based_action_group(self):
        """Test parsing function-based action group format"""
        event = {
            "function": "search_adverse_events_by_drug",
            "parameters": [
                {"name": "drug_name", "value": "trastuzumab"},
                {"name": "limit", "value": "50"},
            ],
        }

        tool_name, parameters = parse_event_for_tool_invocation(event)

        assert tool_name == "search_adverse_events_by_drug"
        assert parameters["drug_name"] == "trastuzumab"
        assert parameters["limit"] == "50"

    def test_parse_api_based_action_group(self):
        """Test parsing API-based action group format"""
        event = {
            "apiPath": "/search_adverse_events_by_drug",
            "requestBody": {
                "content": {
                    "application/json": {
                        "properties": [
                            {"name": "drug_name", "value": "trastuzumab"},
                            {"name": "limit", "value": "50"},
                        ]
                    }
                }
            },
        }

        tool_name, parameters = parse_event_for_tool_invocation(event)

        assert tool_name == "search_adverse_events_by_drug"
        assert parameters["drug_name"] == "trastuzumab"
        assert parameters["limit"] == "50"

    def test_parse_mcp_tool_invocation(self):
        """Test parsing MCP tool invocation format"""
        event = {
            "name": "search_adverse_events_by_drug",
            "arguments": {"drug_name": "trastuzumab", "limit": 50},
        }

        tool_name, parameters = parse_event_for_tool_invocation(event)

        assert tool_name == "search_adverse_events_by_drug"
        assert parameters["drug_name"] == "trastuzumab"
        assert parameters["limit"] == 50

    def test_parse_simple_tool_invocation(self):
        """Test parsing simple tool invocation format"""
        event = {
            "tool_name": "search_adverse_events_by_drug",
            "parameters": {"drug_name": "trastuzumab", "limit": 50},
        }

        tool_name, parameters = parse_event_for_tool_invocation(event)

        assert tool_name == "search_adverse_events_by_drug"
        assert parameters["drug_name"] == "trastuzumab"
        assert parameters["limit"] == 50


class TestToolRouting:
    """Test tool routing and execution"""

    def test_route_search_adverse_events_by_drug(self):
        """Test routing to search_adverse_events_by_drug"""
        tool_instance = Mock(spec=FAERSSearchTool)
        tool_instance.search_adverse_events_by_drug.return_value = {
            "success": True,
            "tool_name": "search_adverse_events_by_drug",
        }

        parameters = {"drug_name": "trastuzumab", "limit": 50}
        result = route_tool_call(
            "search_adverse_events_by_drug", parameters, tool_instance
        )

        assert result["success"] is True
        tool_instance.search_adverse_events_by_drug.assert_called_once_with(
            "trastuzumab", **parameters
        )

    def test_route_health_check(self):
        """Test routing to health_check"""
        tool_instance = Mock(spec=FAERSSearchTool)
        tool_instance.health_check.return_value = {
            "success": True,
            "tool_name": "health_check",
        }

        result = route_tool_call("health_check", {}, tool_instance)

        assert result["success"] is True
        tool_instance.health_check.assert_called_once()

    def test_route_unknown_tool(self):
        """Test routing unknown tool"""
        tool_instance = Mock(spec=FAERSSearchTool)

        result = route_tool_call("unknown_tool", {}, tool_instance)

        assert result["success"] is False
        assert "Unknown tool" in result["error"]
        assert "available_tools" in result

    def test_route_missing_required_parameter(self):
        """Test routing with missing required parameter"""
        tool_instance = Mock(spec=FAERSSearchTool)
        tool_instance._create_error_response.return_value = {
            "success": False,
            "error": "drug_name parameter is required",
        }

        parameters = {"limit": 50}  # Missing drug_name
        result = route_tool_call(
            "search_adverse_events_by_drug", parameters, tool_instance
        )

        assert result["success"] is False
        tool_instance._create_error_response.assert_called_once()


class TestLambdaHandler:
    """Test Lambda handler integration"""

    @patch("index.get_faers_tool")
    def test_lambda_handler_success(self, mock_get_tool):
        """Test successful Lambda handler execution"""
        # Mock tool instance
        mock_tool = Mock(spec=FAERSSearchTool)
        mock_tool.search_adverse_events_by_drug.return_value = {
            "success": True,
            "tool_name": "search_adverse_events_by_drug",
            "results": [],
        }
        mock_get_tool.return_value = mock_tool

        # Test event
        event = {"drug_name": "trastuzumab", "limit": 50}

        context = Mock()
        result = lambda_handler(event, context)

        assert result["statusCode"] == 200
        body = json.loads(result["body"])
        assert body["success"] is True

    @patch("index.get_faers_tool")
    def test_lambda_handler_tool_initialization_failure(self, mock_get_tool):
        """Test Lambda handler with tool initialization failure"""
        mock_get_tool.side_effect = Exception("Tool initialization failed")

        event = {"drug_name": "trastuzumab"}
        context = Mock()

        result = lambda_handler(event, context)

        assert result["statusCode"] == 500
        body = json.loads(result["body"])
        assert body["success"] is False
        assert "Tool initialization failed" in body["error"]

    def test_lambda_handler_unknown_parameters(self):
        """Test Lambda handler with unknown parameters"""
        event = {"unknown_param": "value", "another_unknown": 123}

        context = Mock()
        result = lambda_handler(event, context)

        assert result["statusCode"] == 500
        body = json.loads(result["body"])
        assert body["success"] is False
        assert "Could not infer tool" in body["error"]


class TestErrorHandling:
    """Test error handling and response formatting"""

    def test_create_error_response_data_not_found(self):
        """Test error response for data not found"""
        tool = FAERSSearchTool()

        result = tool._create_error_response(
            "search_adverse_events_by_drug",
            "Drug not found in database",
            query_parameters={"drug_name": "unknown_drug"},
        )

        assert result["success"] is False
        assert result["tool_name"] == "search_adverse_events_by_drug"
        assert result["error_category"] == "DATA_NOT_FOUND"
        assert "Check drug name spelling" in result["suggestions"][0]
        assert result["query_parameters"]["drug_name"] == "unknown_drug"

    def test_create_error_response_timeout(self):
        """Test error response for query timeout"""
        tool = FAERSSearchTool()

        result = tool._create_error_response(
            "search_adverse_events_by_drug", "Query timeout after 300 seconds"
        )

        assert result["success"] is False
        assert result["error_category"] == "QUERY_TIMEOUT"
        assert "Reduce the date range" in result["suggestions"][0]

    def test_create_error_response_access_denied(self):
        """Test error response for access denied"""
        tool = FAERSSearchTool()

        result = tool._create_error_response(
            "search_adverse_events_by_drug", "Access denied to S3 bucket"
        )

        assert result["success"] is False
        assert result["error_category"] == "ACCESS_DENIED"
        assert "IAM permissions" in result["suggestions"][0]


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
