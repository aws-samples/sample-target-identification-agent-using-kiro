#!/usr/bin/env python3
"""
Test script for PubMed Search Tool - Agentcore Gateway Version

This script tests the PubMed tool functionality as it would be invoked by
Amazon Bedrock Agentcore Gateway. It simulates the event structure that
the Lambda function receives from Agentcore.

Run with: python test_pubmed_tool.py
"""

import json
import sys
import os

# Add the current directory to Python path
sys.path.insert(0, os.path.dirname(__file__))

from index import handler as lambda_handler


def create_agentcore_event(tool_name: str, parameters: dict) -> dict:
    """
    Create a mock event as it would come from Agentcore Gateway

    Args:
        tool_name: Name of the tool to invoke
        parameters: Parameters for the tool

    Returns:
        Mock event dictionary
    """
    return {
        "tool_name": tool_name,
        "parameters": parameters,
        "request_id": "test-request-123",
        "agent_id": "test-agent",
        "gateway_id": "test-gateway",
    }


def test_search_literature_by_topic():
    """Test the search_literature_by_topic tool"""
    print("Testing search_literature_by_topic tool...")

    # Test 1: Search for cardiotoxicity literature
    print("\n1. Searching for cardiotoxicity literature...")
    event = create_agentcore_event(
        "search_literature_by_topic",
        {"topic": "cardiotoxicity mechanisms", "limit": 5, "years_back": 3},
    )

    # Simulate parameter-only event (as Agentcore Gateway sends)
    param_event = event["parameters"]

    try:
        response = lambda_handler(param_event, {})
        print(f"Status Code: {response.get('statusCode', 'N/A')}")

        if response.get("statusCode") == 200:
            body = json.loads(response["body"])
            if body.get("success"):
                print(f"✓ Found {body.get('total_results', 0)} articles")
                print(f"  Search query: {body.get('search_query', 'N/A')}")
                print(
                    f"  Date range: {body.get('date_range', {}).get('start')} to {body.get('date_range', {}).get('end')}"
                )

                if body.get("articles"):
                    article = body["articles"][0]
                    print(f"  Top result: {article.get('title', 'N/A')[:100]}...")
                    print(
                        f"  Relevance score: {article.get('agent_summary', {}).get('relevance_score', 'N/A')}"
                    )
                    print(
                        f"  Research type: {article.get('agent_summary', {}).get('research_type', 'N/A')}"
                    )
            else:
                print(f"✗ Search failed: {body.get('error', 'Unknown error')}")
        else:
            print(f"✗ HTTP Error: {response.get('statusCode')}")

    except Exception as e:
        print(f"✗ Test failed: {str(e)}")

    # Test 2: Search for HER2 targeted therapy
    print("\n2. Searching for HER2 targeted therapy...")
    event = create_agentcore_event(
        "search_literature_by_topic", {"topic": "HER2 targeted therapy", "limit": 3}
    )

    param_event = event["parameters"]

    try:
        response = lambda_handler(param_event, {})
        if response.get("statusCode") == 200:
            body = json.loads(response["body"])
            if body.get("success"):
                print(f"✓ Found {body.get('total_results', 0)} articles")
                print(f"  Topic: {body.get('topic')}")
            else:
                print(f"✗ Search failed: {body.get('error')}")
        else:
            print(f"✗ HTTP Error: {response.get('statusCode')}")

    except Exception as e:
        print(f"✗ Test failed: {str(e)}")


def test_search_drug_literature():
    """Test the search_drug_literature tool"""
    print("\n\nTesting search_drug_literature tool...")

    # Test 1: Search for trastuzumab literature
    print("\n1. Searching for trastuzumab literature...")
    event = create_agentcore_event(
        "search_drug_literature",
        {
            "drug_name": "trastuzumab",
            "limit": 5,
            "focus_areas": ["cardiotoxicity", "mechanism of action"],
        },
    )

    param_event = event["parameters"]

    try:
        response = lambda_handler(param_event, {})
        if response.get("statusCode") == 200:
            body = json.loads(response["body"])
            if body.get("success"):
                print(f"✓ Found {body.get('total_results', 0)} articles")
                print(f"  Drug: {body.get('drug_name')}")
                print(f"  Focus areas: {body.get('focus_areas', [])}")

                # Show drug analysis
                analysis = body.get("drug_analysis", {})
                print(f"  Research trends: {analysis.get('research_trends', {})}")
                print(
                    f"  Safety signals: {len(analysis.get('safety_signals', []))} found"
                )
                print(
                    f"  Efficacy indicators: {len(analysis.get('efficacy_indicators', []))} found"
                )

            else:
                print(f"✗ Search failed: {body.get('error')}")
        else:
            print(f"✗ HTTP Error: {response.get('statusCode')}")

    except Exception as e:
        print(f"✗ Test failed: {str(e)}")

    # Test 2: Search for bevacizumab without focus areas
    print("\n2. Searching for bevacizumab literature...")
    event = create_agentcore_event(
        "search_drug_literature", {"drug_name": "bevacizumab", "limit": 3}
    )

    param_event = event["parameters"]

    try:
        response = lambda_handler(param_event, {})
        if response.get("statusCode") == 200:
            body = json.loads(response["body"])
            if body.get("success"):
                print(f"✓ Found {body.get('total_results', 0)} articles")
                print(f"  Drug: {body.get('drug_name')}")
            else:
                print(f"✗ Search failed: {body.get('error')}")
        else:
            print(f"✗ HTTP Error: {response.get('statusCode')}")

    except Exception as e:
        print(f"✗ Test failed: {str(e)}")


def test_search_biomarker_literature():
    """Test the search_biomarker_literature tool"""
    print("\n\nTesting search_biomarker_literature tool...")

    # Test 1: Search for HER2 biomarker literature
    print("\n1. Searching for HER2 biomarker literature...")
    event = create_agentcore_event(
        "search_biomarker_literature",
        {"biomarker": "HER2", "disease_context": "breast cancer", "limit": 5},
    )

    param_event = event["parameters"]

    try:
        response = lambda_handler(param_event, {})
        if response.get("statusCode") == 200:
            body = json.loads(response["body"])
            if body.get("success"):
                print(f"✓ Found {body.get('total_results', 0)} articles")
                print(f"  Biomarker: {body.get('biomarker')}")
                print(f"  Disease context: {body.get('disease_context')}")

                # Show biomarker analysis
                analysis = body.get("biomarker_analysis", {})
                print(
                    f"  Clinical applications: {analysis.get('clinical_applications', {})}"
                )
                print(
                    f"  Validation studies: {len(analysis.get('validation_studies', []))} found"
                )

            else:
                print(f"✗ Search failed: {body.get('error')}")
        else:
            print(f"✗ HTTP Error: {response.get('statusCode')}")

    except Exception as e:
        print(f"✗ Test failed: {str(e)}")

    # Test 2: Search for troponin biomarker
    print("\n2. Searching for troponin biomarker literature...")
    event = create_agentcore_event(
        "search_biomarker_literature", {"biomarker": "troponin", "limit": 3}
    )

    param_event = event["parameters"]

    try:
        response = lambda_handler(param_event, {})
        if response.get("statusCode") == 200:
            body = json.loads(response["body"])
            if body.get("success"):
                print(f"✓ Found {body.get('total_results', 0)} articles")
                print(f"  Biomarker: {body.get('biomarker')}")
            else:
                print(f"✗ Search failed: {body.get('error')}")
        else:
            print(f"✗ HTTP Error: {response.get('statusCode')}")

    except Exception as e:
        print(f"✗ Test failed: {str(e)}")


def test_search_clinical_trials_literature():
    """Test the search_clinical_trials_literature tool"""
    print("\n\nTesting search_clinical_trials_literature tool...")

    # Test 1: Search for trastuzumab clinical trials
    print("\n1. Searching for trastuzumab clinical trials...")
    event = create_agentcore_event(
        "search_clinical_trials_literature",
        {"intervention": "trastuzumab", "condition": "breast cancer", "limit": 5},
    )

    param_event = event["parameters"]

    try:
        response = lambda_handler(param_event, {})
        if response.get("statusCode") == 200:
            body = json.loads(response["body"])
            if body.get("success"):
                print(f"✓ Found {body.get('total_results', 0)} articles")
                print(f"  Intervention: {body.get('intervention')}")
                print(f"  Condition: {body.get('condition')}")

                # Show clinical analysis
                analysis = body.get("clinical_analysis", {})
                print(f"  Study phases: {analysis.get('study_phases', {})}")
                print(
                    f"  Outcome measures: {len(analysis.get('outcome_measures', []))} found"
                )

            else:
                print(f"✗ Search failed: {body.get('error')}")
        else:
            print(f"✗ HTTP Error: {response.get('statusCode')}")

    except Exception as e:
        print(f"✗ Test failed: {str(e)}")

    # Test 2: Search for immunotherapy trials
    print("\n2. Searching for immunotherapy clinical trials...")
    event = create_agentcore_event(
        "search_clinical_trials_literature",
        {"intervention": "immunotherapy", "limit": 3},
    )

    param_event = event["parameters"]

    try:
        response = lambda_handler(param_event, {})
        if response.get("statusCode") == 200:
            body = json.loads(response["body"])
            if body.get("success"):
                print(f"✓ Found {body.get('total_results', 0)} articles")
                print(f"  Intervention: {body.get('intervention')}")
            else:
                print(f"✗ Search failed: {body.get('error')}")
        else:
            print(f"✗ HTTP Error: {response.get('statusCode')}")

    except Exception as e:
        print(f"✗ Test failed: {str(e)}")


def test_parameter_inference():
    """Test parameter-based tool inference"""
    print("\n\nTesting parameter-based tool inference...")

    test_cases = [
        ({"topic": "cancer research"}, "search_literature_by_topic"),
        ({"drug_name": "aspirin"}, "search_drug_literature"),
        ({"biomarker": "PSA"}, "search_biomarker_literature"),
        ({"intervention": "chemotherapy"}, "search_clinical_trials_literature"),
        ({"unknown_param": "test"}, None),
    ]

    for params, expected_tool in test_cases:
        print(f"\nTesting parameters: {params}")
        print(f"Expected tool: {expected_tool}")

        try:
            response = lambda_handler(params, {})

            if expected_tool is None:
                # Should fail with unknown tool
                if response.get("statusCode") == 500:
                    body = json.loads(response["body"])
                    if "Could not infer tool" in body.get("error", ""):
                        print("✓ Correctly rejected unknown parameters")
                    else:
                        print(f"✗ Unexpected error: {body.get('error')}")
                else:
                    print("✗ Should have failed but didn't")
            else:
                # Should succeed or fail gracefully
                if response.get("statusCode") in [200, 500]:
                    print("✓ Tool inference and execution completed")
                else:
                    print(f"✗ Unexpected status code: {response.get('statusCode')}")

        except Exception as e:
            print(f"✗ Test failed: {str(e)}")


def test_error_handling():
    """Test error handling scenarios"""
    print("\n\nTesting error handling...")

    # Test 1: Empty parameters
    print("\n1. Testing empty parameters...")
    try:
        response = lambda_handler({}, {})
        if response.get("statusCode") == 500:
            body = json.loads(response["body"])
            if not body.get("success"):
                print("✓ Correctly handled empty parameters")
            else:
                print("✗ Should have failed with empty parameters")
        else:
            print(f"✗ Unexpected status code: {response.get('statusCode')}")
    except Exception as e:
        print(f"✗ Test failed: {str(e)}")

    # Test 2: Invalid limit values
    print("\n2. Testing invalid limit values...")
    try:
        response = lambda_handler({"topic": "test", "limit": -1}, {})
        # Should handle gracefully
        print("✓ Handled invalid limit value")
    except Exception as e:
        print(f"✗ Test failed: {str(e)}")


def print_integration_guide():
    """Print integration guide for agents"""
    print("\n" + "=" * 80)
    print("PUBMED SEARCH TOOL - INTEGRATION GUIDE")
    print("=" * 80)

    print("\n1. Gateway Configuration:")
    print("   - Create gateway using: python scripts/setup-agentcore-gateway.py")
    print("   - Use MCP endpoint for agent connections")
    print("   - Configure OAuth authentication")

    print("\n2. Available Tools:")
    tools = [
        ("search_literature_by_topic", "Search by research topic/keywords"),
        ("search_drug_literature", "Drug-specific literature analysis"),
        ("search_biomarker_literature", "Biomarker research and validation"),
        ("search_clinical_trials_literature", "Clinical trial and systematic reviews"),
    ]

    for tool_name, description in tools:
        print(f"   - {tool_name}: {description}")

    print("\n3. Agent Integration Examples:")

    print("\n   Drug Profile Analysis Agent:")
    print(
        '   tool_call("search_drug_literature", {"drug_name": "trastuzumab", "focus_areas": ["cardiotoxicity"]})'
    )

    print("\n   Patient Risk Assessment Agent:")
    print(
        '   tool_call("search_biomarker_literature", {"biomarker": "troponin", "disease_context": "heart failure"})'
    )

    print("\n   Molecular Pathway Mapping Agent:")
    print(
        '   tool_call("search_literature_by_topic", {"topic": "HER2 signaling pathway", "years_back": 3})'
    )

    print("\n   Cardioprotection Target Agent:")
    print(
        '   tool_call("search_literature_by_topic", {"topic": "cardioprotective mechanisms"})'
    )

    print("\n   Drug Design Hypothesis Agent:")
    print(
        '   tool_call("search_clinical_trials_literature", {"intervention": "targeted therapy", "condition": "cancer"})'
    )

    print("\n4. Response Structure:")
    print("   - success: Boolean indicating if search was successful")
    print("   - articles: List of processed articles with agent_summary")
    print("   - agent_summary: Relevance score, research type, clinical relevance")
    print(
        "   - analysis: Tool-specific analysis (drug_analysis, biomarker_analysis, etc.)"
    )

    print("\n5. Rate Limiting:")
    print("   - PubMed API: 3 requests per second (built-in rate limiting)")
    print("   - Implement caching for frequently accessed literature")
    print("   - Use appropriate limits to avoid timeouts")


def main():
    """Run all tests"""
    print("PubMed Search Tool - Agentcore Gateway Test Suite")
    print("=" * 60)

    # Run all test functions
    test_search_literature_by_topic()
    test_search_drug_literature()
    test_search_biomarker_literature()
    test_search_clinical_trials_literature()
    test_parameter_inference()
    test_error_handling()

    # Print integration guide
    print_integration_guide()

    print("\nNext steps:")
    print("1. Deploy the CDK stack: npm run cdk deploy")
    print("2. Set up Agentcore Gateway: python scripts/setup-agentcore-gateway.py")
    print("3. Connect your agents to the MCP endpoint")
    print("4. Use the PubMed tools in your agent workflows")


if __name__ == "__main__":
    main()
