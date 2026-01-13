#!/usr/bin/env python3
"""
Test script for FDA Drug Search Tool - Agentcore Gateway Version

This script tests the FDA tool functionality as it would be invoked by
Amazon Bedrock Agentcore Gateway. It simulates the event structure that
the Lambda function receives from Agentcore.

Run with: python test_agentcore_tool.py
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


def test_search_drugs_by_name():
    """Test the search_drugs_by_name tool"""
    print("Testing search_drugs_by_name tool...")

    # Test 1: Search for Herceptin
    print("\n1. Searching for Herceptin...")
    event = create_agentcore_event(
        "search_drugs_by_name", {"drug_name": "Herceptin", "limit": 5}
    )

    try:
        response = lambda_handler(event, None)
        result = json.loads(response["body"])

        if result.get("success"):
            print(f"✓ Found {result.get('total_results', 0)} results")
            if result.get("results"):
                first_result = result["results"][0]
                summary = first_result.get("agent_summary", {})
                print(f"  - Application: {first_result.get('application_number')}")
                print(f"  - Sponsor: {first_result.get('sponsor_name')}")
                print(
                    f"  - Active Ingredients: {summary.get('active_ingredients', [])}"
                )
                print(f"  - Status: {summary.get('current_status')}")
        else:
            print(f"✗ Search failed: {result.get('error', 'Unknown error')}")

    except Exception as e:
        print(f"✗ Test failed: {str(e)}")

    # Test 2: Search for trastuzumab (active ingredient)
    print("\n2. Searching for trastuzumab (active ingredient)...")
    event = create_agentcore_event(
        "search_drugs_by_name", {"drug_name": "trastuzumab", "limit": 3}
    )

    try:
        response = lambda_handler(event, None)
        result = json.loads(response["body"])

        if result.get("success"):
            print(f"✓ Found {result.get('total_results', 0)} results")
        else:
            print(f"✗ Search failed: {result.get('error', 'Unknown error')}")

    except Exception as e:
        print(f"✗ Test failed: {str(e)}")


def test_search_drugs_by_sponsor():
    """Test the search_drugs_by_sponsor tool"""
    print("\n\nTesting search_drugs_by_sponsor tool...")

    print("\n1. Searching for Genentech portfolio...")
    event = create_agentcore_event(
        "search_drugs_by_sponsor", {"sponsor_name": "Genentech", "limit": 10}
    )

    try:
        response = lambda_handler(event, None)
        result = json.loads(response["body"])

        if result.get("success"):
            print(f"✓ Found {result.get('total_drugs', 0)} drugs")
            portfolio = result.get("portfolio_analysis", {})
            print(f"  - Approved drugs: {portfolio.get('total_approved', 0)}")
            print(
                f"  - Active ingredients: {len(portfolio.get('active_ingredients', []))}"
            )
            print(
                f"  - Dosage forms: {list(portfolio.get('dosage_form_distribution', {}).keys())}"
            )
        else:
            print(f"✗ Search failed: {result.get('error', 'Unknown error')}")

    except Exception as e:
        print(f"✗ Test failed: {str(e)}")


def test_search_cardiotoxic_drugs():
    """Test the search_cardiotoxic_drugs tool"""
    print("\n\nTesting search_cardiotoxic_drugs tool...")

    print("\n1. Searching for cardiotoxic drugs...")
    event = create_agentcore_event("search_cardiotoxic_drugs", {"limit": 20})

    try:
        response = lambda_handler(event, None)
        result = json.loads(response["body"])

        if result.get("success"):
            print(f"✓ Found {result.get('total_drugs', 0)} cardiotoxic drugs")
            risk_analysis = result.get("risk_analysis", {})
            risk_dist = risk_analysis.get("risk_distribution", {})
            print(f"  - High risk: {risk_dist.get('HIGH', 0)}")
            print(f"  - Moderate risk: {risk_dist.get('MODERATE', 0)}")
            print(f"  - Low risk: {risk_dist.get('LOW', 0)}")

            recommendations = risk_analysis.get("recommendations", [])
            if recommendations:
                print("  - Recommendations:")
                for rec in recommendations:
                    print(f"    * {rec}")
        else:
            print(f"✗ Search failed: {result.get('error', 'Unknown error')}")

    except Exception as e:
        print(f"✗ Test failed: {str(e)}")


def test_get_drug_approval_history():
    """Test the get_drug_approval_history tool"""
    print("\n\nTesting get_drug_approval_history tool...")

    print("\n1. Getting approval history for Herceptin (NDA021743)...")
    event = create_agentcore_event(
        "get_drug_approval_history", {"application_number": "NDA021743"}
    )

    try:
        response = lambda_handler(event, None)
        result = json.loads(response["body"])

        if result.get("success"):
            print("✓ Retrieved approval history")
            drug_info = result.get("drug_info", {})
            summary = drug_info.get("agent_summary", {})
            print(f"  - Application: {result.get('application_number')}")
            print(f"  - Sponsor: {drug_info.get('sponsor_name')}")
            print(f"  - Submissions: {summary.get('submission_count', 0)}")

            timeline = result.get("approval_timeline", [])
            if timeline:
                print(f"  - Timeline events: {len(timeline)}")
                for event in timeline[:3]:  # Show first 3 events
                    print(
                        f"    * {event.get('date')}: {event.get('type')} - {event.get('status')}"
                    )

            reg_summary = result.get("regulatory_summary", {})
            print(f"  - First approval: {reg_summary.get('first_approval')}")
            print(f"  - Priority review: {reg_summary.get('has_priority_review')}")
        else:
            print(f"✗ Search failed: {result.get('error', 'Unknown error')}")

    except Exception as e:
        print(f"✗ Test failed: {str(e)}")


def test_invalid_tool():
    """Test invalid tool name handling"""
    print("\n\nTesting invalid tool handling...")

    print("\n1. Testing invalid tool name...")
    event = create_agentcore_event("invalid_tool_name", {"some_param": "value"})

    try:
        response = lambda_handler(event, None)
        result = json.loads(response["body"])

        if not result.get("success"):
            print("✓ Invalid tool properly rejected")
            print(f"  - Error: {result.get('error')}")
            available_tools = result.get("available_tools", [])
            print(f"  - Available tools: {', '.join(available_tools)}")
        else:
            print("✗ Invalid tool should have been rejected")

    except Exception as e:
        print(f"✗ Test failed: {str(e)}")


def test_agent_integration_scenarios():
    """Test scenarios that agents would commonly use"""
    print("\n\nTesting Agent Integration Scenarios...")

    scenarios = [
        {
            "name": "Drug Profile Analysis Agent - Herceptin Research",
            "tool": "search_drugs_by_name",
            "params": {"drug_name": "Herceptin", "limit": 5},
            "description": "Agent researching Herceptin for cardiotoxicity analysis",
        },
        {
            "name": "Patient Risk Assessment Agent - Cardiotoxic Drugs",
            "tool": "search_cardiotoxic_drugs",
            "params": {"limit": 30},
            "description": "Agent identifying drugs with cardiac safety concerns",
        },
        {
            "name": "Competitive Intelligence Agent - Genentech Portfolio",
            "tool": "search_drugs_by_sponsor",
            "params": {"sponsor_name": "Genentech", "limit": 25},
            "description": "Agent analyzing competitor drug portfolio",
        },
        {
            "name": "Regulatory Affairs Agent - Approval Timeline",
            "tool": "get_drug_approval_history",
            "params": {"application_number": "NDA021743"},
            "description": "Agent researching regulatory approval process",
        },
    ]

    for i, scenario in enumerate(scenarios, 1):
        print(f"\n{i}. {scenario['name']}")
        print(f"   Description: {scenario['description']}")
        print(f"   Tool: {scenario['tool']}")
        print(f"   Parameters: {scenario['params']}")

        event = create_agentcore_event(scenario["tool"], scenario["params"])

        try:
            response = lambda_handler(event, None)
            result = json.loads(response["body"])

            if result.get("success"):
                print("   ✓ Scenario completed successfully")

                # Extract key metrics based on tool type
                if scenario["tool"] == "search_drugs_by_name":
                    print(f"   - Found {result.get('total_results', 0)} drug records")
                elif scenario["tool"] == "search_cardiotoxic_drugs":
                    risk_analysis = result.get("risk_analysis", {})
                    total_high_risk = risk_analysis.get("risk_distribution", {}).get(
                        "HIGH", 0
                    )
                    print(
                        f"   - Identified {total_high_risk} high-risk cardiotoxic drugs"
                    )
                elif scenario["tool"] == "search_drugs_by_sponsor":
                    print(
                        f"   - Analyzed {result.get('total_drugs', 0)} drugs in portfolio"
                    )
                elif scenario["tool"] == "get_drug_approval_history":
                    timeline = result.get("approval_timeline", [])
                    print(f"   - Retrieved {len(timeline)} regulatory events")
            else:
                print(f"   ✗ Scenario failed: {result.get('error', 'Unknown error')}")

        except Exception as e:
            print(f"   ✗ Scenario failed: {str(e)}")


def create_agentcore_integration_guide():
    """Create integration guide for agents"""
    print("\n\nAgentcore Gateway Integration Guide:")
    print("=" * 50)

    print("\n1. Gateway Configuration:")
    print("   - Create gateway using: python scripts/setup-agentcore-gateway.py")
    print("   - Use MCP endpoint for agent connections")
    print("   - Configure OAuth authentication")

    print("\n2. Available Tools:")
    tools = [
        {
            "name": "search_drugs_by_name",
            "use_case": "Drug profile analysis, mechanism research",
            "example": '{"drug_name": "Herceptin", "limit": 10}',
        },
        {
            "name": "search_drugs_by_sponsor",
            "use_case": "Competitive intelligence, portfolio analysis",
            "example": '{"sponsor_name": "Genentech", "limit": 20}',
        },
        {
            "name": "search_cardiotoxic_drugs",
            "use_case": "Safety assessment, risk analysis",
            "example": '{"limit": 50}',
        },
        {
            "name": "get_drug_approval_history",
            "use_case": "Regulatory research, timeline analysis",
            "example": '{"application_number": "NDA021743"}',
        },
    ]

    for tool in tools:
        print(f"\n   {tool['name']}:")
        print(f"     Use case: {tool['use_case']}")
        print(f"     Example: {tool['example']}")

    print("\n3. Agent Integration Pattern:")
    print("""
   # Connect to Agentcore Gateway
   mcp_client = MCPClient(gateway_url, oauth_token)
   
   # Invoke FDA tool
   result = mcp_client.call_tool("search_drugs_by_name", {
       "drug_name": "trastuzumab",
       "limit": 10
   })
   
   # Process results
   if result["success"]:
       drugs = result["results"]
       for drug in drugs:
           agent_summary = drug["agent_summary"]
           # Use structured data for analysis
   """)


def main():
    """Main test function"""
    print("FDA Drug Search Tool - Agentcore Gateway Testing")
    print("=" * 60)

    # Test individual tools
    test_search_drugs_by_name()
    test_search_drugs_by_sponsor()
    test_search_cardiotoxic_drugs()
    test_get_drug_approval_history()
    test_invalid_tool()

    # Test agent integration scenarios
    test_agent_integration_scenarios()

    # Show integration guide
    create_agentcore_integration_guide()

    print("\n" + "=" * 60)
    print("Testing completed!")
    print("\nNext steps:")
    print("1. Deploy the CDK stack: npm run cdk deploy")
    print("2. Set up Agentcore Gateway: python scripts/setup-agentcore-gateway.py")
    print("3. Connect your agents to the MCP endpoint")
    print("4. Use the FDA tools in your agent workflows")


if __name__ == "__main__":
    main()
