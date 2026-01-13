"""
Deployment utilities for agent framework

Provides reusable functions for agent deployment, IAM role creation,
environment variable management, and deployment monitoring.
"""

import os
import json
import time
import boto3
from typing import Dict, Any, List, Optional
from boto3.session import Session
from bedrock_agentcore_starter_toolkit import Runtime
from .retry_utils import RetryHandler, AWSWaiterHelper


def create_standard_iam_role(agent_name: str, additional_permissions: Optional[List[Dict[str, Any]]] = None) -> Dict[str, Any]:
    """
    Create IAM role using standard template with optional additional permissions
    
    Args:
        agent_name: Name of the agent for role naming
        additional_permissions: Optional list of additional IAM statements
        
    Returns:
        dict: Created IAM role information
    """
    iam_client = boto3.client('iam')
    agentcore_role_name = f'agentcore-{agent_name}-role'
    boto_session = Session()
    region = boto_session.region_name
    account_id = boto3.client("sts").get_caller_identity()["Account"]
    
    # Load standard IAM role template
    template_path = os.path.join(os.path.dirname(__file__), 'templates', 'iam_role.json')
    with open(template_path, 'r') as f:
        role_policy_template = f.read()
    
    # Replace template variables
    role_policy_json = role_policy_template.replace('${region}', region)
    role_policy_json = role_policy_json.replace('${account_id}', account_id)
    role_policy_json = role_policy_json.replace('${agent_name}', agent_name)
    
    role_policy = json.loads(role_policy_json)
    
    # Add additional permissions if provided
    if additional_permissions:
        role_policy['Statement'].extend(additional_permissions)
    
    assume_role_policy_document = {
        "Version": "2012-10-17",
        "Statement": [
            {
                "Sid": "AssumeRolePolicy",
                "Effect": "Allow",
                "Principal": {
                    "Service": "bedrock-agentcore.amazonaws.com"
                },
                "Action": "sts:AssumeRole",
                "Condition": {
                    "StringEquals": {
                        "aws:SourceAccount": f"{account_id}"
                    },
                    "ArnLike": {
                        "aws:SourceArn": f"arn:aws:bedrock-agentcore:{region}:{account_id}:*"
                    }
                }
            }
        ]
    }

    assume_role_policy_document_json = json.dumps(assume_role_policy_document)
    role_policy_document = json.dumps(role_policy)
    
    # Create IAM Role for the agent
    try:
        agentcore_iam_role = iam_client.create_role(
            RoleName=agentcore_role_name,
            AssumeRolePolicyDocument=assume_role_policy_document_json
        )
        print(f"✅ Created IAM role: {agentcore_role_name}")

        # Wait for role to be available
        AWSWaiterHelper.wait_for_iam_role(agentcore_role_name, timeout=30)
    except iam_client.exceptions.EntityAlreadyExistsException:
        print("Role already exists -- deleting and creating it again")
        policies = iam_client.list_role_policies(
            RoleName=agentcore_role_name,
            MaxItems=100
        )
        for policy_name in policies['PolicyNames']:
            iam_client.delete_role_policy(
                RoleName=agentcore_role_name,
                PolicyName=policy_name
            )
        print(f"Deleting {agentcore_role_name}")
        iam_client.delete_role(RoleName=agentcore_role_name)
        print(f"Recreating {agentcore_role_name}")
        agentcore_iam_role = iam_client.create_role(
            RoleName=agentcore_role_name,
            AssumeRolePolicyDocument=assume_role_policy_document_json
        )

    # Attach the role policy
    print(f"Attaching role policy to {agentcore_role_name}")
    try:
        iam_client.put_role_policy(
            PolicyDocument=role_policy_document,
            PolicyName="AgentCorePolicy",
            RoleName=agentcore_role_name
        )
        print("✅ IAM role policy attached successfully")
    except Exception as e:
        print(f"Error attaching policy: {e}")
        raise

    return agentcore_iam_role


def get_standard_env_vars(agent_name: str, **overrides) -> Dict[str, str]:
    """
    Get standard environment variables with agent-specific overrides
    
    Args:
        agent_name: Name of the agent
        **overrides: Additional or override environment variables
        
    Returns:
        dict: Environment variables for the agent
    """
    # Standard environment variables
    env_vars = {
        # AWS configuration
        "AWS_DEFAULT_REGION": os.getenv("AWS_REGION", "us-east-1"),
        "AWS_REGION": os.getenv("AWS_REGION", "us-east-1"),
        
        # Agent configuration
        "AGENT_NAME": os.getenv("AGENT_NAME", agent_name),
        "AGENT_DESCRIPTION": os.getenv("AGENT_DESCRIPTION", f"{agent_name} for pharmaceutical research"),
        
        # Model configuration
        "BEDROCK_MODEL_ID": os.getenv("BEDROCK_MODEL_ID", "us.anthropic.claude-haiku-4-5-20251001-v1:0"),
        
        # Database Gateway configuration
        "DATABASE_GATEWAY_PARAMETER_NAME": os.getenv("DATABASE_GATEWAY_PARAMETER_NAME", "LambdaMcpServer-Database-Gateway"),
        
        # Observability configuration
        "POWERTOOLS_SERVICE_NAME": agent_name,
        "POWERTOOLS_LOG_LEVEL": os.getenv("POWERTOOLS_LOG_LEVEL", "INFO"),
        
        # OpenTelemetry configuration
        "OTEL_SERVICE_NAME": agent_name,
        "OTEL_RESOURCE_ATTRIBUTES": f"service.name={agent_name},service.version=1.0.0",
        "OTEL_PROPAGATORS": "tracecontext,baggage,xray",
        "OTEL_PYTHON_DISABLED_INSTRUMENTATIONS": "urllib3,botocore",  # Disable botocore to avoid Bedrock instrumentation issues
    }
    
    # Apply overrides
    env_vars.update(overrides)
    
    return env_vars


def create_agentcore_client() -> tuple:
    """Create AgentCore client with proper session"""
    boto_session = Session()
    agentcore_client = boto3.client('bedrock-agentcore-control', region_name=boto_session.region_name)
    return (boto_session, agentcore_client)


def get_gateway_endpoint(agentcore_client, gateway_id: str) -> Optional[str]:
    """Get gateway endpoint URL from AgentCore"""
    try:
        response = agentcore_client.get_gateway(gatewayId=gateway_id)
        return response.get('gateway', {}).get('endpoint')
    except Exception as e:
        print(f"Error getting gateway endpoint: {e}")
        return None


def deploy_agent(agent_name: str, execution_role_arn: Optional[str] = None, 
                gateway_id: Optional[str] = None, **config) -> str:
    """
    Deploy an agent using standardized deployment workflow
    
    Args:
        agent_name: Name of the agent to deploy
        execution_role_arn: Optional existing IAM role ARN
        gateway_id: Optional gateway ID for tool access
        **config: Additional configuration options
        
    Returns:
        str: Deployed agent ARN
    """
    print(f"🚀 Starting deployment for agent: {agent_name}")
    
    # Create AgentCore client
    try:
        (boto_session, agentcore_client) = create_agentcore_client()
        aws_region = boto_session.region_name
        print(f"✅ AgentCore client created for region: {aws_region}")
    except Exception as e:
        print(f"❌ Error creating AgentCore client: {e}")
        raise
    
    # Create IAM role if not provided
    if not execution_role_arn:
        print("Creating IAM role for agent...")
        try:
            iam_role = create_standard_iam_role(agent_name)
            execution_role_arn = iam_role['Role']['Arn']
            print(f"✅ Created IAM role: {execution_role_arn}")
            # Wait for role to propagate across AWS
            role_name = agentcore_role_name = f'agentcore-{agent_name}-role'
            AWSWaiterHelper.wait_for_iam_role(role_name, timeout=60)
        except Exception as e:
            print(f"❌ Error creating IAM role: {e}")
            raise
    
    # Get standard environment variables
    env_vars = get_standard_env_vars(agent_name, **config.get('env_overrides', {}))
    
    # Get gateway endpoint if gateway_id is provided
    if gateway_id:
        try:
            gateway_endpoint = get_gateway_endpoint(agentcore_client, gateway_id)
            if gateway_endpoint:
                env_vars["GATEWAY_ENDPOINT"] = gateway_endpoint
                print(f"✅ Gateway endpoint configured: {gateway_endpoint}")
            else:
                print("⚠️  Gateway endpoint is empty")
        except Exception as e:
            print(f"⚠️  Warning: Could not get gateway endpoint: {e}")
    
    print(f"📋 Environment variables configured: {len(env_vars)} variables")
    
    # Initialize AgentCore Runtime
    agentcore_runtime = Runtime()
    
    print("⚙️  Configuring Agent Runtime...")
    try:
        response = agentcore_runtime.configure(
            entrypoint=config.get('entrypoint', 'agent.py'),
            execution_role=execution_role_arn,
            auto_create_ecr=True,
            requirements_file=config.get('requirements_file', 'requirements.txt'),
            region=aws_region,
            agent_name=agent_name,
        )
        print("✅ Agent Runtime configuration successful")
    except Exception as e:
        print(f"❌ Configuration failed: {e}")
        raise
    
    print("🚀 Launching Agent...")
    try:
        launch_result = agentcore_runtime.launch(env_vars=env_vars)
        agent_arn = launch_result.agent_arn
        print(f"✅ Agent created with ARN: {agent_arn}")
    except Exception as e:
        if "already exists" in str(e) or "ConflictException" in str(e):
            print("Agent already exists, updating instead...")
            try:
                # Try to update the existing agent
                launch_result = agentcore_runtime.launch(env_vars=env_vars, auto_update_on_conflict=True)
                agent_arn = launch_result.agent_arn
                print(f"✅ Agent updated with ARN: {agent_arn}")
            except Exception as update_error:
                print(f"❌ Update failed: {update_error}")
                raise
        else:
            print(f"❌ Launch failed: {e}")
            raise
    
    # Monitor deployment
    final_status = monitor_deployment_status(agentcore_runtime)
    
    if final_status == 'READY':
        print("🎉 Agent deployment successful!")
        
        # Quick test
        print("🧪 Running quick test...")
        try:
            test_response = agentcore_runtime.invoke({
                "prompt": "Hello! Can you help me with analysis?"
            })
            print(f"✅ Test response received: {str(test_response)[:100]}...")
        except Exception as e:
            print(f"⚠️  Test invocation failed: {e}")
    else:
        print(f"❌ Agent deployment failed with status: {final_status}")
        raise Exception(f"Deployment failed with status: {final_status}")
    
    return agent_arn


def monitor_deployment_status(runtime) -> str:
    """
    Monitor deployment status until completion
    
    Args:
        runtime: AgentCore Runtime instance
        
    Returns:
        str: Final deployment status
    """
    print("📊 Monitoring deployment status...")
    
    try:
        # Use AWS waiter helper for AgentCore endpoint
        final_status = AWSWaiterHelper.wait_for_agentcore_endpoint(
            runtime=runtime,
            timeout=300,
            interval=10
        )
        
        if final_status:
            print(f"Final status: {final_status}")
            return final_status
        else:
            print("Error: Unable to determine final status")
            return "UNKNOWN"
        
    except Exception as e:
        print(f"Error monitoring deployment: {e}")
        return "UNKNOWN"


def cleanup_docker_files(script_dir: str):
    """Clean up existing docker files before configuration"""
    cleanup_files = [".dockerignore", "Dockerfile", ".bedrock_agentcore.yaml"]
    for cleanup_file in cleanup_files:
        file_path = os.path.join(script_dir, cleanup_file)
        if os.path.exists(file_path):
            os.remove(file_path)
            print(f"Removed {cleanup_file}")


def setup_dockerignore(script_dir: str, files_to_copy: List[str]):
    """Set up .dockerignore file with standard exclusions"""
    excluded_prefixes = ('.venv', '.ipynb_checkpoints', '__pycache__', '.git', 'images')
    dockerignoreappend = ['.venv/', '.ipynb_checkpoints/', '__pycache__/', '.git/', 'images/', '.env*']
    
    # Add specific files to exclude (not everything not in files_to_copy)
    specific_excludes = ['deploy.py', '.bedrock_agentcore.yaml', 'README.md']
    dockerignoreappend.extend(specific_excludes)
    
    for root, dirs, files in os.walk(script_dir):
        # Modify dirs in-place to exclude unwanted directories
        dirs[:] = [d for d in dirs if not d.startswith(excluded_prefixes)]
        
        relativePathDir = os.path.split(root)[-1]
        
        if root != script_dir:
            if relativePathDir.startswith(excluded_prefixes):
                dockerignoreappend.append(f"{relativePathDir}/")
    
    print("📝 Setting up .dockerignore file...")
    with open(os.path.join(script_dir, ".dockerignore"), "a") as f:
        f.write("\n")
        f.write("# Auto-generated exclusions\n")
        for ignorefile in dockerignoreappend:
            f.write(ignorefile + "\n")
    
    print("✅ .dockerignore file configured")