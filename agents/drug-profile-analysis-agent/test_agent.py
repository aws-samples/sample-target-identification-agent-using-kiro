"""
Simple Test script for Drug Profile Analysis Agent

Tests the agent with three specific drug analysis prompts.
"""

import os
import boto3
from botocore.config import Config
import time
import argparse
from typing import Dict, Any
import json
import re
import uuid

def parse_sse_response(raw_response: str) -> str:
    """
    Parse Server-Sent Events (SSE) format response and combine all data chunks
    
    Args:
        raw_response: Raw SSE response string
        
    Returns:
        str: Combined response text with proper formatting
    """
    # Find all data: lines and extract the content
    data_lines = re.findall(r'data: "(.*?)"', raw_response)
    
    # Join all the data chunks together
    combined_response = ''.join(data_lines)
    
    # Replace escaped newlines with actual newlines
    combined_response = combined_response.replace('\\n', '\n')
    
    # Replace escaped tabs with actual tabs
    combined_response = combined_response.replace('\\t', '\t')
    
    return combined_response

def test_agent(agent_arn: str, prompt: str) -> Dict[str, Any]:
    """
    Test the agent with a single prompt
    
    Args:
        agent_arn: ARN of the agent to test
        prompt: Prompt to send to the agent
        
    Returns:
        dict: Test result with status, response, timing, etc.
    """
    try:
        # Configure boto3 with increased timeouts
        config = Config(
            read_timeout=900,  # 15 minutes
            connect_timeout=300,
            retries={'max_attempts': 2, 'mode': 'standard'},
            region_name='us-east-1'
        )
        
        # Create AgentCore client with explicit region and config
        client = boto3.client('bedrock-agentcore', config=config)
        
        print(f"📤 Sending prompt: {prompt[:50]}...")
        
        # Record start time
        start_time = time.time()
        
        # Generate a unique session ID for this test
        session_id = str(uuid.uuid4())
        
        # Prepare the payload
        payload = json.dumps({"prompt": prompt}).encode()
        
        # Invoke the agent
        response = client.invoke_agent_runtime(
            agentRuntimeArn=agent_arn,
            runtimeSessionId=session_id,
            payload=payload
        )
        
        # Record end time
        end_time = time.time()
        response_time = end_time - start_time
        
        # Extract response - handle different response formats
        raw_response_text = ""
        if 'response' in response:
            raw_response = response['response']
            if hasattr(raw_response, 'read'):
                raw_response_text = raw_response.read().decode('utf-8')
            else:
                raw_response_text = str(raw_response)
        elif 'body' in response:
            raw_body = response['body']
            if hasattr(raw_body, 'read'):
                raw_response_text = raw_body.read().decode('utf-8')
            else:
                raw_response_text = str(raw_body)
        else:
            # Try to parse the entire response
            raw_response_text = json.dumps(response, indent=2, default=str)
        
        # Parse SSE format if it contains data: lines
        if 'data: "' in raw_response_text:
            agent_response = parse_sse_response(raw_response_text)
        else:
            agent_response = raw_response_text
        
        print(f"✅ Response received in {response_time:.2f}s")
        print(f"📝 Response content:")
        print("-" * 40)
        print(agent_response)
        print("-" * 40)

        return {
            'status': 'PASSED',
            'response': agent_response,
            'response_time': response_time
        }
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        return {
            'status': 'FAILED',
            'error': str(e),
            'response_time': 0,
            'response_length': 0
        }


def main():
    """Main testing function"""
    
    print("🧪 Drug Profile Analysis Agent - Simple Test Suite")
    print("=" * 60)
    
    # Parse command line arguments
    parser = argparse.ArgumentParser(
        description='Test Drug Profile Analysis Agent with specific prompts'
    )
    parser.add_argument('--agent-arn', help='Agent ARN to test', default='arn:aws:bedrock-agentcore:us-east-1:366950153493:runtime/drug_agent-dOe8sd3pag')
    
    args = parser.parse_args()
    
    # Get agent ARN from argument or environment
    agent_arn = args.agent_arn or os.environ.get("NEW_AGENT_ARN")
    
    if not agent_arn:
        print("❌ No agent ARN provided!")
        print("\nPlease provide the agent ARN in one of these ways:")
        print("1. Set environment variable: export NEW_AGENT_ARN='your-agent-arn'")
        print("2. Pass as argument: python test_agent_refactored.py --agent-arn 'your-agent-arn'")
        print("\nTo find your agent ARN:")
        print("- Check the deployment output")
        print("- Or go to AWS Console > Bedrock > AgentCore > Runtimes")
        return False
    
    print(f"🎯 Testing Agent: {agent_arn}")
    
    # Define test prompts
    test_prompts = [
        "What drugs used to treat breast cancer?",
        "What is the complete mechanism of action for Herceptin?",
        "What are all documented toxicities associated with Herceptin?"
    ]
    
    # Run tests
    results = []
    total_time = 0
    
    for i, prompt in enumerate(test_prompts, 1):
        print(f"\n🔍 Test {i}/{len(test_prompts)}")
        print("-" * 40)
        
        result = test_agent(agent_arn, prompt)
        results.append({
            'prompt': prompt,
            'result': result
        })
        
        total_time += result.get('response_time', 0)
    
    # Print summary
    print(f"\n📊 Test Summary")
    print("=" * 60)
    
    passed = sum(1 for r in results if r['result']['status'] == 'PASSED')
    failed = len(results) - passed
    
    print(f"Total Tests: {len(results)}")
    print(f"Passed: {passed}")
    print(f"Failed: {failed}")
    print(f"Success Rate: {(passed/len(results)*100):.1f}%")
    print(f"Total Time: {total_time:.2f}s")
    print(f"Average Time: {(total_time/len(results)):.2f}s")
    
    # Show individual results
    print(f"\n📋 Individual Results:")
    for i, test in enumerate(results, 1):
        status_icon = "✅" if test['result']['status'] == 'PASSED' else "❌"
        print(f"{status_icon} Test {i}: {test['result']['status']}")
        print(f"   Prompt: {test['prompt']}")
        print(f"   Time: {test['result'].get('response_time', 0):.2f}s")
        if test['result']['status'] == 'PASSED':
            response = test['result'].get('response', '')
            print(f"   Response: {response}")
        elif test['result']['status'] == 'FAILED':
            print(f"   Error: {test['result'].get('error', 'Unknown error')}")
        print()
    
    if failed == 0:
        print("🎉 All tests passed!")
        return True
    else:
        print(f"⚠️  {failed} test(s) failed")
        return False


if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)