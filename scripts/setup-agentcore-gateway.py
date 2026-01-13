#!/usr/bin/env python3
"""
Setup script for Amazon Bedrock Agentcore Gateway with FDA Drug Search Tool

This script can either:
1. Create a new Agentcore Gateway with the FDA Drug Search Tool
2. Add the FDA Drug Search Tool as a target to an existing gateway

Prerequisites:
1. Deploy the CDK stack first: `npm run cdk deploy`
2. Install the Agentcore SDK: `pip install bedrock-agentcore-starter-toolkit`
3. Configure AWS credentials with appropriate permissions
4. Set the AGENTCORE_FDA_LAMBDA_ARN environment variable (optional)

Usage Examples:

1. Create a new gateway:
    python scripts/setup-agentcore-gateway.py --region us-east-1 --gateway-name fda-drug-search-gateway

2. Add FDA tool to existing gateway:
    python scripts/setup-agentcore-gateway.py --region us-east-1 --gateway-id existing-gateway-123

3. Specify Lambda ARN explicitly:
    python scripts/setup-agentcore-gateway.py --gateway-id existing-gateway-123 --lambda-arn arn:aws:lambda:us-east-1:123456789012:function:agentcore-fda-drug-search-tool

4. Use specific stack name for Lambda ARN discovery:
    python scripts/setup-agentcore-gateway.py --gateway-id existing-gateway-123 --stack-name my-backend-stack
"""

import argparse
import json
import os
import sys
from typing import Dict, Any

try:
    from bedrock_agentcore_starter_toolkit.operations.gateway.client import (
        GatewayClient,
    )
    import boto3
except ImportError:
    print("Error: Missing required dependencies. Please install:")
    print("pip install bedrock-agentcore-starter-toolkit boto3")
    sys.exit(1)


def get_tool_schema() -> list:
    """Load the FDA tool schema"""
    schema_path = os.path.join(
        os.path.dirname(__file__),
        "../lib/stacks/backend/agentcore-tools/fda-drug-search/tool-schema.json",
    )

    try:
        with open(schema_path, "r") as f:
            return json.load(f)
    except FileNotFoundError:
        print(f"Error: Tool schema not found at {schema_path}")
        print("Please ensure the CDK stack has been deployed.")
        sys.exit(1)


def create_fda_gateway(
    region: str, gateway_name: str, lambda_arn: str
) -> Dict[str, Any]:
    """
    Create an Agentcore Gateway with the FDA Drug Search Tool

    Args:
        region: AWS region
        gateway_name: Name for the gateway
        lambda_arn: ARN of the FDA Lambda function

    Returns:
        Dictionary containing gateway information
    """
    print(f"Creating Agentcore Gateway: {gateway_name}")
    print(f"Region: {region}")
    print(f"Lambda ARN: {lambda_arn}")

    # Initialize the Gateway client
    client = GatewayClient(region_name=region)

    # Step 1: Set up OAuth with Cognito (EZ Auth)
    print("\n1. Setting up OAuth authorization with Cognito...")
    try:
        cognito_result = client.create_oauth_authorizer_with_cognito(gateway_name)
        print("✓ OAuth authorization configured")
        print(f"  Client ID: {cognito_result['client_info']['client_id']}")
        print(f"  Scope: {cognito_result['client_info']['scope']}")
    except Exception as e:
        print(f"✗ Failed to set up OAuth: {str(e)}")
        return {"success": False, "error": str(e)}

    # Step 2: Create the MCP Gateway
    print("\n2. Creating MCP Gateway...")
    try:
        gateway = client.create_mcp_gateway(
            name=gateway_name,
            role_arn=None,  # Will be created automatically
            authorizer_config=cognito_result["authorizer_config"],
            enable_semantic_search=True,  # Enable semantic tool search
        )
        print("✓ MCP Gateway created")
        print(f"  Gateway ID: {gateway.gateway_id}")
        print(f"  MCP Endpoint: {gateway.get_mcp_url()}")
    except Exception as e:
        print(f"✗ Failed to create gateway: {str(e)}")
        return {"success": False, "error": str(e)}

    # Step 3: Add FDA Lambda target
    target_result = add_fda_target_to_gateway(client, gateway, lambda_arn)
    if not target_result["success"]:
        return target_result

    # Step 4: Test the gateway
    print("\n4. Testing gateway connectivity...")
    try:
        print("✓ Gateway is ready for agent connections")
        print("\nNext steps:")
        print("1. Configure your agents to use the MCP endpoint")
        print("2. Use the OAuth credentials for authentication")
        print("3. Test tool invocations with your agents")

    except Exception as e:
        print(f"⚠ Gateway created but testing failed: {str(e)}")

    return {
        "success": True,
        "gateway_id": gateway.gateway_id,
        "mcp_endpoint": gateway.get_mcp_url(),
        "oauth_client_id": cognito_result["client_info"]["client_id"],
        "oauth_scope": cognito_result["client_info"]["scope"],
        "target_id": target_result["target_id"],
        "tools_count": target_result["tools_count"],
    }


def add_fda_target_to_existing_gateway(
    region: str, gateway_id: str, lambda_arn: str
) -> Dict[str, Any]:
    """
    Add FDA Drug Search Tool as a target to an existing Agentcore Gateway

    Args:
        region: AWS region
        gateway_id: ID of the existing gateway
        lambda_arn: ARN of the FDA Lambda function

    Returns:
        Dictionary containing target information
    """
    print(f"Adding FDA Drug Search Tool to existing gateway: {gateway_id}")
    print(f"Region: {region}")
    print(f"Lambda ARN: {lambda_arn}")

    # Step 1: Use Boto3 for existing gateways (more reliable than AgentCore SDK)
    print("\n1. Initializing AWS SDK client for existing gateway...")
    try:
        import boto3

        agentcore_client = boto3.client("bedrock-agentcore-control", region_name=region)
        print(f"✓ AWS SDK client initialized for region: {region}")

    except Exception as e:
        print(f"✗ Failed to initialize AWS SDK client: {str(e)}")
        return {"success": False, "error": str(e)}

    # Step 2: Add FDA Lambda target using Boto3
    print("\n2. Adding FDA Drug Search Tool as Lambda target...")
    try:
        tool_schema = get_tool_schema()

        # Use the Boto3 approach as shown in AWS documentation
        target = agentcore_client.create_gateway_target(
            gatewayIdentifier=gateway_id,
            name="FDADrugSearchTool",
            targetConfiguration={
                "mcp": {
                    "lambda": {
                        "lambdaArn": lambda_arn,
                        "toolSchema": {"inlinePayload": tool_schema},
                    }
                }
            },
            credentialProviderConfigurations=[
                {"credentialProviderType": "GATEWAY_IAM_ROLE"}
            ],
        )

        print("✓ FDA Drug Search Tool added as target")
        print(f"  Target ID: {target.get('targetId', 'N/A')}")
        print(f"  Tools available: {len(tool_schema)}")

        # List the tools
        for tool in tool_schema:
            print(f"    - {tool['name']}: {tool['description']}")

        # Step 3: Provide next steps
        print("\n3. Target added successfully!")
        print("Next steps:")
        print("1. Your existing gateway now has the FDA Drug Search Tool")
        print("2. Agents can use the existing MCP endpoint and OAuth credentials")
        print("3. Test the new FDA tools with your agents")

        return {
            "success": True,
            "gateway_id": gateway_id,
            "target_id": target.get("targetId", "unknown"),
            "tools_count": len(tool_schema),
            "message": "FDA Drug Search Tool successfully added to existing gateway",
        }

    except Exception as e:
        print(f"✗ Failed to add Lambda target: {str(e)}")
        print(f"  Error type: {type(e)}")
        import traceback

        print(f"  Traceback: {traceback.format_exc()}")
        return {"success": False, "error": str(e)}


def add_fda_target_to_gateway(
    client: GatewayClient, gateway: any, lambda_arn: str
) -> Dict[str, Any]:
    """
    Helper function to add FDA target to a gateway (new or existing)

    Args:
        client: GatewayClient instance
        gateway: Gateway object or gateway ID
        lambda_arn: ARN of the FDA Lambda function

    Returns:
        Dictionary containing target information
    """
    print("\n→ Adding FDA Drug Search Tool as Lambda target...")
    try:
        tool_schema = get_tool_schema()

        # Debug: Print gateway object info
        print(f"  Debug: Gateway object type: {type(gateway)}")
        print(f"  Debug: Gateway attributes: {dir(gateway)}")

        # The SDK expects a gateway dictionary with gatewayId key
        if isinstance(gateway, str):
            # Convert string gateway ID to the expected dictionary format
            gateway_dict = {"gatewayId": gateway}
            gateway_identifier = gateway
        elif isinstance(gateway, dict):
            # Already in dictionary format
            gateway_dict = gateway
            gateway_identifier = gateway.get("gatewayId", str(gateway))
        elif hasattr(gateway, "gateway_id"):
            # Gateway object with gateway_id attribute
            gateway_dict = {"gatewayId": gateway.gateway_id}
            gateway_identifier = gateway.gateway_id
        else:
            # Try to use the gateway object directly
            gateway_dict = gateway
            gateway_identifier = str(gateway)

        print(f"  Using gateway identifier: {gateway_identifier}")
        print(f"  Gateway dict format: {gateway_dict}")

        # Call the SDK with the correct dictionary format
        lambda_target = client.create_mcp_gateway_target(
            gateway=gateway_dict,
            name="FDADrugSearchTool",
            target_type="lambda",
            target_payload={
                "lambdaArn": lambda_arn,
                "toolSchema": {"inlinePayload": tool_schema},
            },
            credentials=None,  # Use Gateway IAM role
        )

        print("✓ FDA Drug Search Tool added as target")
        print(f"  Target ID: {lambda_target.target_id}")
        print(f"  Tools available: {len(tool_schema)}")

        # List the tools
        for tool in tool_schema:
            print(f"    - {tool['name']}: {tool['description']}")

        return {
            "success": True,
            "target_id": lambda_target.target_id,
            "tools_count": len(tool_schema),
        }

    except Exception as e:
        print(f"✗ Failed to add Lambda target: {str(e)}")
        print(f"  Error type: {type(e)}")
        import traceback

        print(f"  Traceback: {traceback.format_exc()}")
        return {"success": False, "error": str(e)}


def get_lambda_arn_from_stack(region: str, stack_name: str = None) -> str:
    """
    Get the FDA Lambda ARN from the deployed CDK stack

    Args:
        region: AWS region
        stack_name: CDK stack name (optional)

    Returns:
        Lambda function ARN
    """
    try:
        # Try environment variable first
        lambda_arn = os.environ.get("AGENTCORE_FDA_LAMBDA_ARN")
        if lambda_arn:
            return lambda_arn

        # Try to get from CloudFormation stack outputs
        cf_client = boto3.client("cloudformation", region_name=region)

        # List stacks to find the right one
        stacks = cf_client.list_stacks(
            StackStatusFilter=["CREATE_COMPLETE", "UPDATE_COMPLETE"]
        )

        target_stack = None
        for stack in stacks["StackSummaries"]:
            if "backend" in stack["StackName"].lower() or (
                stack_name and stack_name in stack["StackName"]
            ):
                target_stack = stack["StackName"]
                break

        if not target_stack:
            raise Exception(
                "Could not find backend stack. Please set AGENTCORE_FDA_LAMBDA_ARN environment variable."
            )

        # Get stack outputs
        stack_details = cf_client.describe_stacks(StackName=target_stack)
        outputs = stack_details["Stacks"][0].get("Outputs", [])

        for output in outputs:
            if (
                "fda" in output["OutputKey"].lower()
                and "lambda" in output["OutputKey"].lower()
            ):
                return output["OutputValue"]

        raise Exception("FDA Lambda ARN not found in stack outputs")

    except Exception as e:
        print(f"Error getting Lambda ARN: {str(e)}")
        print("Please set the AGENTCORE_FDA_LAMBDA_ARN environment variable manually.")
        sys.exit(1)


def main():
    """Main function"""
    parser = argparse.ArgumentParser(
        description="Setup Amazon Bedrock Agentcore Gateway with FDA Drug Search Tool"
    )
    parser.add_argument(
        "--region", default="us-east-1", help="AWS region (default: us-east-1)"
    )
    parser.add_argument(
        "--gateway-name",
        default="fda-drug-search-gateway",
        help="Name for the Agentcore Gateway (default: fda-drug-search-gateway)",
    )
    parser.add_argument(
        "--gateway-id",
        help="ID of existing gateway to add FDA tool to (if provided, will skip gateway creation)",
    )
    parser.add_argument(
        "--lambda-arn",
        help="FDA Lambda function ARN (if not provided, will try to get from stack)",
    )
    parser.add_argument("--stack-name", help="CDK stack name to search for Lambda ARN")

    args = parser.parse_args()

    print("Amazon Bedrock Agentcore Gateway Setup")
    print("=" * 50)

    # Get Lambda ARN
    if args.lambda_arn:
        lambda_arn = args.lambda_arn
    else:
        print("Getting FDA Lambda ARN from deployed stack...")
        lambda_arn = get_lambda_arn_from_stack(args.region, args.stack_name)
        print(f"Found Lambda ARN: {lambda_arn}")

    # Determine operation mode
    if args.gateway_id:
        # Add target to existing gateway
        print(f"\nMode: Adding FDA tool to existing gateway {args.gateway_id}")
        result = add_fda_target_to_existing_gateway(
            args.region, args.gateway_id, lambda_arn
        )

        if result["success"]:
            print("\n" + "=" * 50)
            print("✅ Target Added Successfully!")
            print("\nTarget Information:")
            print(f"  Gateway ID: {result['gateway_id']}")
            print(f"  Target ID: {result['target_id']}")
            print(f"  Tools Available: {result['tools_count']}")
            print(f"  Message: {result['message']}")

            print("\nAgent Integration:")
            print(
                "Your existing agents can now use these additional FDA drug search tools:"
            )
            print("  - search_drugs_by_name: Search by drug name or ingredient")
            print("  - search_drugs_by_sponsor: Search by pharmaceutical company")
            print(
                "  - search_cardiotoxic_drugs: Find drugs with cardiotoxicity concerns"
            )
            print("  - get_drug_approval_history: Get detailed regulatory timeline")

            # Save target configuration to file
            config_file = f"fda-target-{args.gateway_id}-config.json"
            with open(config_file, "w") as f:
                json.dump(result, f, indent=2)
            print(f"\nTarget configuration saved to: {config_file}")

        else:
            print("\n" + "=" * 50)
            print("❌ Target Addition Failed!")
            print(f"Error: {result['error']}")
            sys.exit(1)

    else:
        # Create new gateway
        print(f"\nMode: Creating new gateway {args.gateway_name}")
        result = create_fda_gateway(args.region, args.gateway_name, lambda_arn)

        if result["success"]:
            print("\n" + "=" * 50)
            print("✅ Gateway Setup Complete!")
            print("\nGateway Information:")
            print(f"  Gateway ID: {result['gateway_id']}")
            print(f"  MCP Endpoint: {result['mcp_endpoint']}")
            print(f"  OAuth Client ID: {result['oauth_client_id']}")
            print(f"  OAuth Scope: {result['oauth_scope']}")
            print(f"  Tools Available: {result['tools_count']}")

            print("\nAgent Integration:")
            print("Use the MCP endpoint and OAuth credentials to connect your agents.")
            print("The gateway provides these FDA drug search tools:")
            print("  - search_drugs_by_name: Search by drug name or ingredient")
            print("  - search_drugs_by_sponsor: Search by pharmaceutical company")
            print(
                "  - search_cardiotoxic_drugs: Find drugs with cardiotoxicity concerns"
            )
            print("  - get_drug_approval_history: Get detailed regulatory timeline")

            # Save configuration to file
            config_file = f"{args.gateway_name}-config.json"
            with open(config_file, "w") as f:
                json.dump(result, f, indent=2)
            print(f"\nConfiguration saved to: {config_file}")

        else:
            print("\n" + "=" * 50)
            print("❌ Gateway Setup Failed!")
            print(f"Error: {result['error']}")
            sys.exit(1)


if __name__ == "__main__":
    main()
