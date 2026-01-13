"""
Deployment script for Medical Supervisor Agent Runtime

This version uses the agent framework deployment utilities for simplified,
standardized deployment with reduced code duplication.
"""

import os
import sys
import argparse
import boto3
import json
from dotenv import load_dotenv

# Add framework to path
framework_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'framework')
sys.path.insert(0, framework_path)

from deploy_utils import deploy_agent, cleanup_docker_files, setup_dockerignore

# Reading environment variables from .env files
load_dotenv()

def update_supervisor_permissions(agent_name: str, drug_agent_arn: str, patient_agent_arn: str, cardio_agent_arn: str = None, region: str = "us-east-1"):
    """
    Update the supervisor agent IAM role with permissions to invoke sub-agents and access Parameter Store
    
    Args:
        agent_name: Name of the supervisor agent
        drug_agent_arn: ARN of the drug profile analysis agent
        patient_agent_arn: ARN of the patient risk assessment agent
        cardio_agent_arn: ARN of the cardioprotection target agent (optional)
        region: AWS region
    """
    try:
        iam_client = boto3.client('iam')
        sts = boto3.client('sts')
        account_id = sts.get_caller_identity()['Account']
        
        # Construct role name (follows AgentCore naming convention)
        role_name = f"agentcore-{agent_name}-role"
        
        # Sub-agent ARNs
        sub_agent_arns = [drug_agent_arn, patient_agent_arn]
        if cardio_agent_arn:
            sub_agent_arns.append(cardio_agent_arn)
        
        # Parameter Store ARNs
        sub_agent_parameter_arns = [
            f"arn:aws:ssm:{region}:{account_id}:parameter/agents/drug_profile_analysis_agent_arn",
            f"arn:aws:ssm:{region}:{account_id}:parameter/agents/patient_risk_assessment_agent_arn",
            f"arn:aws:ssm:{region}:{account_id}:parameter/agents/cardioprotection_target_agent_arn"
        ]
        
        # Create the policy document with comprehensive permissions
        orchestrator_permissions = {
            "Version": "2012-10-17",
            "Statement": [
                {
                    "Sid": "BedrockAgentCoreInvoke",
                    "Effect": "Allow",
                    "Action": [
                        "bedrock-agentcore:InvokeAgentRuntime"
                    ],
                    "Resource": "*"
                },
                {
                    "Sid": "BedrockModelAccess",
                    "Effect": "Allow",
                    "Action": [
                        "bedrock:InvokeModel",
                        "bedrock:InvokeModelWithResponseStream",
                        "bedrock:Converse",
                        "bedrock:ConverseStream"
                    ],
                    "Resource": "*"
                },
                {
                    "Sid": "ParameterStoreAccess",
                    "Effect": "Allow",
                    "Action": [
                        "ssm:GetParameter"
                    ],
                    "Resource": [
                        f"arn:aws:ssm:{region}:{account_id}:parameter/agents/*_arn"
                    ]
                },
                {
                    "Sid": "CloudWatchLogsAccess",
                    "Effect": "Allow",
                    "Action": [
                        "logs:CreateLogGroup",
                        "logs:CreateLogStream",
                        "logs:PutLogEvents"
                    ],
                    "Resource": [
                        f"arn:aws:logs:{region}:{account_id}:log-group:/aws/bedrock-agentcore/{agent_name}:*"
                    ]
                }
            ]
        }
        
        print(f"🔐 Updating IAM permissions for role: {role_name}")
        print(f"   Adding permissions for:")
        print(f"   - bedrock-agentcore:InvokeAgentRuntime (sub-agent invocation)")
        print(f"   - bedrock:Converse* (Bedrock model access)")
        print(f"   - ssm:GetParameter (Parameter Store access)")
        print(f"   - logs:* (CloudWatch Logs access)")
        
        # Apply the policy to the role
        iam_client.put_role_policy(
            RoleName=role_name,
            PolicyName="SupervisorAgentDelegationPolicy",
            PolicyDocument=json.dumps(orchestrator_permissions)
        )
        
        print(f"✅ Successfully updated IAM permissions for {role_name}")
        print(f"   Policy name: SupervisorAgentDelegationPolicy")
        return True
        
    except Exception as e:
        print(f"⚠️  Failed to update IAM permissions: {e}")
        print("   Please check your IAM permissions and try redeploying.")
        return False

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
        prog='medical_supervisor_agent_runtime',
        description='Medical Supervisor Agent with Agents as Tools (Framework Version)',
        epilog='Input Parameters'
    )
    
    parser.add_argument('--gateway_id', help="Gateway Id (optional)")
    parser.add_argument('--agent_name', help="Name of the agent", default="medical_supervisor_agent")
    parser.add_argument('--execution_role', help="IAM execution role ARN")
    parser.add_argument('--drug_agent_arn', help="ARN of the Drug Profile Analysis Agent", 
                       default="arn:aws:bedrock-agentcore:us-east-1:366950153493:runtime/drug_profile_analysis_agent_framework-ELrVHm488d")
    parser.add_argument('--patient_agent_arn', help="ARN of the Patient Risk Assessment Agent",
                       default="arn:aws:bedrock-agentcore:us-east-1:366950153493:runtime/patient_risk_agent-XPSsF7E6Qz")
    parser.add_argument('--cardio_agent_arn', help="ARN of the Cardioprotection Target Agent (optional)")
    
    args = parser.parse_args()
    
    if args.agent_name is None:
        args.agent_name = os.getenv("AGENT_NAME", "medical_supervisor_agent")
    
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
        "supervisor_agent.py",
        "agent_tools.py",
        "requirements.txt",
        "framework/"  # Include the copied framework directory
    ]
    
    # Clean up existing docker files
    cleanup_docker_files(script_dir)
    
    # Set up .dockerignore
    setup_dockerignore(script_dir, files_to_copy)
    
    # Environment variable overrides specific to this agent
    env_overrides = {
        "AGENT_DESCRIPTION": "Medical Supervisor Agent for coordinating specialized medical agents (Framework Version)",
        "BEDROCK_MODEL_ID": os.getenv("BEDROCK_MODEL_ID", "us.anthropic.claude-haiku-4-5-20251001-v1:0"),
        "AWS_REGION": "us-east-1",
        "AWS_DEFAULT_REGION": "us-east-1",
        "DRUG_AGENT_PARAMETER_PATH": "/agents/drug_profile_analysis_agent_arn",
        "PATIENT_AGENT_PARAMETER_PATH": "/agents/patient_risk_assessment_agent_arn",
        "AGENT_TIMEOUT": "900"
    }
    
    # Deployment configuration
    deploy_config = {
        'entrypoint': 'supervisor_agent.py',  # Use the framework-based agent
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
        
        # Automatically update IAM permissions
        print(f"\n🔐 Setting up IAM permissions for supervisor agent...")
        
        # Try to get cardio agent ARN from Parameter Store if not provided
        cardio_arn = args.cardio_agent_arn
        if not cardio_arn:
            try:
                ssm_client = boto3.client('ssm', region_name='us-east-1')
                response = ssm_client.get_parameter(Name='/agents/cardioprotection_target_agent_arn')
                cardio_arn = response['Parameter']['Value']
                print(f"   Found Cardioprotection Agent ARN in Parameter Store")
            except:
                print(f"   Cardioprotection Agent ARN not found (optional)")
        
        permissions_success = update_supervisor_permissions(
            agent_name=args.agent_name,
            drug_agent_arn=args.drug_agent_arn,
            patient_agent_arn=args.patient_agent_arn,
            cardio_agent_arn=cardio_arn
        )
        
        if permissions_success:
            print(f"\n🎉 Complete! The Medical Supervisor Agent is ready to use.")
            print(f"   Test with: python test_agent.py --agent-arn {agent_arn}")
        else:
            print(f"\n⚠️  Deployment successful but permissions setup failed.")
            print(f"   Please check IAM permissions and try redeploying or contact support.")
        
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