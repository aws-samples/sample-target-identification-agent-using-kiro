#!/usr/bin/env python3
"""
Test script for AlphaFold MCP Server - Agentcore Gateway Version

This script tests the AlphaFold tool functionality as it would be invoked by
Amazon Bedrock Agentcore Gateway. It simulates the event structure that
the Lambda function receives from Agentcore.

Run with: python test_agentcore_tool.py
"""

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


def test_get_structure():
    """Test the get_structure tool"""
    print("Testing get_structure tool...")

    # Test 1: Get p53 structure
    print("\n1. Getting p53 structure (P04637)...")
    event = create_agentcore_event("get_structure", {"uniprot_id": "P04637"})

    try:
        response = lambda_handler(event, None)

        if response.get("success"):
            print("✓ Structure retrieved successfully")
            data = response.get("data", {})
            print(f"  - UniProt ID: {data.get('uniprot_id')}")
            print(f"  - Gene: {data.get('gene')}")
            print(f"  - Organism: {data.get('organism')}")
            print(f"  - Confidence: {data.get('global_metric_value')}")
        else:
            print(f"✗ Failed: {response.get('error', 'Unknown error')}")

    except Exception as e:
        print(f"✗ Test failed: {str(e)}")


def test_check_availability():
    """Test the check_availability tool"""
    print("\n\nTesting check_availability tool...")

    print("\n1. Checking availability for ERBB2 (P04626)...")
    event = create_agentcore_event("check_availability", {"uniprot_id": "P04626"})

    try:
        response = lambda_handler(event, None)

        if response.get("success"):
            data = response.get("data", {})
            print("✓ Availability check completed")
            print(f"  - Available: {data.get('available')}")
            print(f"  - UniProt ID: {data.get('uniprot_id')}")
            if data.get("available"):
                print(f"  - Gene: {data.get('gene')}")
                print(f"  - Quality: {data.get('structure_quality')}")
        else:
            print(f"✗ Failed: {response.get('error', 'Unknown error')}")

    except Exception as e:
        print(f"✗ Test failed: {str(e)}")


def test_search_structures():
    """Test the search_structures tool"""
    print("\n\nTesting search_structures tool...")

    print("\n1. Searching for 'kinase' proteins...")
    event = create_agentcore_event("search_structures", {"query": "kinase", "size": 10})

    try:
        response = lambda_handler(event, None)

        if response.get("success"):
            data = response.get("data", {})
            print(f"✓ Found {data.get('total_results', 0)} results")
            results = data.get("results", [])
            if results:
                print("  - Sample results:")
                for i, result in enumerate(results[:3], 1):
                    print(
                        f"    {i}. {result.get('gene', 'N/A')} - {result.get('protein_name', 'N/A')}"
                    )
        else:
            print(f"✗ Failed: {response.get('error', 'Unknown error')}")

    except Exception as e:
        print(f"✗ Test failed: {str(e)}")


def test_batch_structure_info():
    """Test the batch_structure_info tool"""
    print("\n\nTesting batch_structure_info tool...")

    print("\n1. Getting batch info for multiple proteins...")
    event = create_agentcore_event(
        "batch_structure_info", {"uniprot_ids": ["P04637", "P04626", "Q9Y6K9"]}
    )

    try:
        response = lambda_handler(event, None)

        if response.get("success"):
            data = response.get("data", {})
            print(f"✓ Processed {data.get('processed_count', 0)} proteins")
            results = data.get("results", [])
            if results:
                print("  - Results:")
                for result in results:
                    status = "✓" if result.get("success") else "✗"
                    print(
                        f"    {status} {result.get('uniprot_id')}: {result.get('gene', 'N/A')}"
                    )
        else:
            print(f"✗ Failed: {response.get('error', 'Unknown error')}")

    except Exception as e:
        print(f"✗ Test failed: {str(e)}")


def test_invalid_tool():
    """Test invalid tool name handling"""
    print("\n\nTesting invalid tool handling...")

    print("\n1. Testing invalid tool name...")
    event = create_agentcore_event("invalid_tool_name", {"some_param": "value"})

    try:
        response = lambda_handler(event, None)

        if not response.get("success"):
            print("✓ Invalid tool properly rejected")
            print(f"  - Error: {response.get('error')}")
            available_tools = response.get("available_tools", [])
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
            "name": "Drug Design Agent - HER2 Structure Analysis",
            "tool": "get_structure",
            "params": {"uniprot_id": "P04626"},
            "description": "Agent analyzing HER2 structure for drug design",
        },
        {
            "name": "Target Identification Agent - Kinase Search",
            "tool": "search_structures",
            "params": {"query": "protein kinase", "size": 20},
            "description": "Agent searching for kinase targets",
        },
        {
            "name": "Pathway Analysis Agent - Batch Processing",
            "tool": "batch_structure_info",
            "params": {"uniprot_ids": ["P04637", "P04626", "P53350"]},
            "description": "Agent analyzing multiple pathway proteins",
        },
        {
            "name": "Safety Assessment Agent - Structure Availability",
            "tool": "check_availability",
            "params": {"uniprot_id": "Q9Y6K9"},
            "description": "Agent checking structure availability for safety analysis",
        },
    ]

    for i, scenario in enumerate(scenarios, 1):
        print(f"\n{i}. {scenario['name']}")
        print(f"   Description: {scenario['description']}")
        print(f"   Tool: {scenario['tool']}")

        event = create_agentcore_event(scenario["tool"], scenario["params"])

        try:
            response = lambda_handler(event, None)

            if response.get("success"):
                print("   ✓ Scenario completed successfully")

                # Extract key metrics based on tool type
                data = response.get("data", {})
                if scenario["tool"] == "get_structure":
                    print(f"   - Retrieved structure for {data.get('gene', 'N/A')}")
                elif scenario["tool"] == "search_structures":
                    print(
                        f"   - Found {data.get('total_results', 0)} matching structures"
                    )
                elif scenario["tool"] == "batch_structure_info":
                    print(f"   - Processed {data.get('processed_count', 0)} proteins")
                elif scenario["tool"] == "check_availability":
                    available = data.get("available", False)
                    print(f"   - Structure available: {available}")
            else:
                print(f"   ✗ Scenario failed: {response.get('error', 'Unknown error')}")

        except Exception as e:
            print(f"   ✗ Scenario failed: {str(e)}")


def create_agentcore_integration_guide():
    """Create integration guide for agents"""
    print("\n\nAgentcore Gateway Integration Guide:")
    print("=" * 50)

    print("\n1. Available Tools:")
    tools = [
        {
            "name": "get_structure",
            "use_case": "Retrieve complete protein structure predictions",
            "example": '{"uniprot_id": "P04637"}',
        },
        {
            "name": "check_availability",
            "use_case": "Check if structure prediction is available",
            "example": '{"uniprot_id": "P04626"}',
        },
        {
            "name": "search_structures",
            "use_case": "Search for proteins by name or gene symbol",
            "example": '{"query": "kinase", "size": 25}',
        },
        {
            "name": "find_similar_structures",
            "use_case": "Find structurally similar proteins",
            "example": '{"uniprot_id": "P04637", "threshold": 0.7}',
        },
        {
            "name": "get_confidence_scores",
            "use_case": "Get per-residue confidence scores",
            "example": '{"uniprot_id": "P04637"}',
        },
        {
            "name": "batch_structure_info",
            "use_case": "Process multiple proteins simultaneously",
            "example": '{"uniprot_ids": ["P04637", "P04626"]}',
        },
        {
            "name": "batch_confidence_analysis",
            "use_case": "Compare confidence scores across proteins",
            "example": '{"uniprot_ids": ["P04637", "P04626"]}',
        },
    ]

    for tool in tools:
        print(f"\n   {tool['name']}:")
        print(f"     Use case: {tool['use_case']}")
        print(f"     Example: {tool['example']}")

    print("\n2. Integration Pattern:")
    print("""
   # Connect to Agentcore Gateway
   mcp_client = MCPClient(gateway_url, oauth_token)
   
   # Invoke AlphaFold tool
   result = mcp_client.call_tool("get_structure", {
       "uniprot_id": "P04637"
   })
   
   # Process results
   if result["success"]:
       structure = result["data"]
       confidence = structure["global_metric_value"]
       # Use structure data for analysis
   """)


def main():
    """Main test function"""
    print("AlphaFold MCP Server - Agentcore Gateway Testing")
    print("=" * 60)

    # Test individual tools
    test_get_structure()
    test_check_availability()
    test_search_structures()
    test_batch_structure_info()
    test_invalid_tool()

    # Test agent integration scenarios
    test_agent_integration_scenarios()

    # Show integration guide
    create_agentcore_integration_guide()

    print("\n" + "=" * 60)
    print("Testing completed!")
    print("\nNext steps:")
    print("1. Deploy the CDK stack: npx cdk deploy")
    print("2. The AlphaFold Lambda is deployed as 'agentcore-alphafold-mcp-server'")
    print("3. Use the AlphaFold tools in your agent workflows")


if __name__ == "__main__":
    main()
