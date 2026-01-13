"""
Deployment script for Unified Research Agent

This version uses the agent framework deployment utilities for simplified,
standardized deployment with reduced code duplication.
"""

import os
import sys
import argparse
import boto3
from dotenv import load_dotenv

# Add framework to path
framework_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'framework')
sys.path.insert(0, framework_path)

from deploy_utils import deploy_agent, cleanup_docker_files, setup_dockerignore

# Reading environment variables from .env files
load_dotenv()

def main():
    """Main deployment function using framework utilities"""
    
    # Force region to us-east-1
    os.environ['AWS_REGION'] = 'us-east-1'
    os.environ['AWS_DEFAULT_REGION'] = 'us-east-1'
    
    # Get current script directory
    script_dir = os.path.dirname(os.path.abspath(__file__))
    print(f"Python file directory: {script_dir}")
    
    # Change to the script directory to ensure relative paths work correctly
    os.chdir(script_dir)
    print(f"Changed working directory to: {os.getcwd()}")
    
    # Setting parameters
    parser = argparse.ArgumentParser(
        prog='unified_research_agent_runtime',
        description='Unified Research Agent with multi-domain pharmaceutical expertise (Framework Version)',
        epilog='Input Parameters'
    )
    
    parser.add_argument('--gateway_id', help="Gateway Id (optional - will use database gateway)")
    parser.add_argument('--agent_name', help="Name of the agent", default="unified_research_agent")
    parser.add_argument('--execution_role', help="IAM execution role ARN")
    
    args = parser.parse_args()
    
    if args.agent_name is None:
        args.agent_name = os.getenv("AGENT_NAME", "unified_research_agent")
    
    print(f"🚀 Deploying agent: {args.agent_name}")
    if args.gateway_id:
        print(f"   Gateway ID: {args.gateway_id}")
    
    # Use shared framework directory directly
    framework_dir = os.path.join(os.path.dirname(script_dir), 'framework')
    print(f"✅ Using shared framework from: {framework_dir}")
    
    # Copy framework files to agent directory for deployment
    import shutil
    
    # Create temporary framework directory in agent directory
    local_framework_dir = os.path.join(script_dir, 'framework')
    if os.path.exists(local_framework_dir):
        shutil.rmtree(local_framework_dir)
    
    # Copy the entire framework directory
    shutil.copytree(framework_dir, local_framework_dir)
    print(f"✅ Copied framework directory for deployment")
    
    # Files to copy for deployment
    files_to_copy = [
        "unified_research_agent.py",
        "requirements.txt",
        "framework/"  # Include the copied framework directory
    ]
    
    # Clean up existing docker files
    cleanup_docker_files(script_dir)
    
    # Set up .dockerignore
    setup_dockerignore(script_dir, files_to_copy)
    
    # Environment variable overrides specific to this agent
    env_overrides = {
        "AGENT_DESCRIPTION": "Unified Research Agent with multi-domain pharmaceutical expertise (Framework Version)",
        "BEDROCK_MODEL_ID": os.getenv("BEDROCK_MODEL_ID", "us.anthropic.claude-haiku-4-5-20251001-v1:0"),
        "AWS_REGION": "us-east-1",
        "AWS_DEFAULT_REGION": "us-east-1",
        "OBSERVABILITY_LEVEL": os.getenv("OBSERVABILITY_LEVEL", "STANDARD"),  # STANDARD for debugging, MINIMAL for production
        "TOOLS_CACHE_TTL": os.getenv("TOOLS_CACHE_TTL", "300"),  # Cache tools for 5 minutes
        "AGENTCORE_MEMORY_ID": os.getenv("AGENTCORE_MEMORY_ID", ""),  # AgentCore Memory ID for conversation persistence
        # Force Python logging to stdout for CloudWatch
        "PYTHONUNBUFFERED": "1",
        # Enable detailed logging
        "LOG_LEVEL": "INFO",
    }
    
    # Deployment configuration
    deploy_config = {
        'entrypoint': 'unified_research_agent.py',  # Use the framework-based agent
        'requirements_file': 'requirements.txt',
        'env_overrides': env_overrides
    }
    
    try:
        # Deploy using framework utilities
        agent_arn = deploy_agent(
            agent_name=args.agent_name,
            execution_role_arn=args.execution_role,
            gateway_id=args.gateway_id,
            **deploy_config
        )
        
        print(f"\n🎉 Deployment completed successfully!")
        print(f"   Agent ARN: {agent_arn}")
        print(f"   Agent Name: {args.agent_name}")
        
        # Automatically store agent ARN in Parameter Store
        try:
            print(f"\n📝 Storing agent ARN in Parameter Store...")
            ssm_client = boto3.client('ssm', region_name='us-east-1')
            parameter_name = f"/agents/{args.agent_name}_arn"
            
            ssm_client.put_parameter(
                Name=parameter_name,
                Value=agent_arn,
                Type='String',
                Description=f'ARN for {args.agent_name}',
                Overwrite=True
            )
            
            print(f"✅ Agent ARN stored in Parameter Store: {parameter_name}")
            print(f"   The Medical Supervisor Agent can now access this agent automatically!")
            
        except Exception as ssm_error:
            print(f"\n⚠️  Warning: Could not store ARN in Parameter Store: {ssm_error}")
            print(f"   You can manually store it with:")
            print(f"   aws ssm put-parameter --name '{parameter_name}' --value '{agent_arn}' --type String --overwrite")
        
        return agent_arn
        
    except Exception as e:
        print(f"\n❌ Deployment failed: {e}")
        return None
    finally:
        # Clean up temporary framework directory
        local_framework_dir = os.path.join(script_dir, 'framework')
        if os.path.exists(local_framework_dir):
            shutil.rmtree(local_framework_dir)
            print("🧹 Cleaned up temporary framework directory")


if __name__ == "__main__":
    result = main()
    exit(0 if result else 1)
