"""
Lambda function to save conversation turns to AgentCore Memory.
Invoked asynchronously by the stream Lambda after streaming completes.
"""

import json
import os
import logging
import time
import boto3
from bedrock_agentcore.memory import MemorySessionManager
from bedrock_agentcore.memory.constants import MessageRole, ConversationalMessage

# Configure logging
logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Initialize CloudWatch client for metrics
cloudwatch = boto3.client('cloudwatch')

# Initialize memory manager
memory_id = os.environ.get('AGENTCORE_MEMORY_ID')
region = os.environ.get('AWS_REGION')  # Automatically provided by Lambda

if not memory_id:
    raise ValueError("AGENTCORE_MEMORY_ID environment variable is required")

memory_manager = MemorySessionManager(
    memory_id=memory_id,
    region_name=region
)

def truncate_message(message: str, max_length: int = 8500) -> str:
    """
    Truncate message to fit within AgentCore's character limit.
    
    AWS Bedrock AgentCore has a 9000 character limit per message.
    We use 8500 to leave buffer for metadata and formatting.
    
    Args:
        message: The message text to truncate
        max_length: Maximum allowed length (default 8500)
    
    Returns:
        Truncated message with indicator if truncation occurred
    """
    if len(message) <= max_length:
        return message
    
    # Truncate and add indicator
    truncation_msg = "\n\n[... Response truncated due to length limit ...]"
    available_length = max_length - len(truncation_msg)
    
    return message[:available_length] + truncation_msg

def handler(event, context):
    """
    Save conversation turn to AgentCore Memory.
    Invoked asynchronously by the stream Lambda.
    
    Expected event structure:
    {
        "session_id": "uuid",
        "user_id": "cognito-sub",
        "user_message": "User's message text",
        "agent_response": "Agent's response text",
        "research_name": "Optional research name for session metadata"
    }
    
    Returns:
    {
        "statusCode": 200 | 500,
        "error": "error message" (if failed)
    }
    """
    try:
        # Extract parameters from event
        session_id = event['session_id']
        user_id = event['user_id']
        user_message = event['user_message']
        agent_response = event['agent_response']
        research_name = event.get('research_name')  # Optional
        
        # Truncate messages to fit within AgentCore's 9000 char limit
        user_message = truncate_message(user_message)
        agent_response = truncate_message(agent_response)
        
        logger.info(f"Saving turn for session {session_id}, user {user_id}, research_name: {research_name}")
        
        start_time = time.time()
        
        # Create memory session
        user_session = memory_manager.create_memory_session(
            actor_id=user_id,
            session_id=session_id
        )
        
        # If research_name is provided, check if this is the first turn
        # by checking if the session has any existing events
        if research_name:
            try:
                existing_events = memory_manager.list_events(
                    actor_id=user_id,
                    session_id=session_id,
                    max_results=1,
                    include_payload=False
                )
                
                # If no existing events, this is the first turn - save research name as metadata
                if not existing_events or len(existing_events) == 0:
                    logger.info(f"First turn for session {session_id}, saving research name: {research_name}")
                    # Save research name as a special system message
                    user_session.add_turns(
                        messages=[
                            ConversationalMessage(
                                f"__RESEARCH_NAME__:{research_name}", 
                                MessageRole.ASSISTANT
                            )
                        ]
                    )
            except Exception as e:
                logger.warning(f"Failed to check/save research name: {e}")
                # Continue anyway - research name is non-critical
        
        # Save conversation turn
        logger.info(f"Adding conversation turn to session {session_id}")
        user_session.add_turns(
            messages=[
                ConversationalMessage(user_message, MessageRole.USER),
                ConversationalMessage(agent_response, MessageRole.ASSISTANT)
            ]
        )
        
        # Calculate duration
        duration_ms = (time.time() - start_time) * 1000
        
        logger.info(f"Successfully saved turn for session {session_id} in {duration_ms:.2f}ms")
        
        # Emit success metric
        try:
            cloudwatch.put_metric_data(
                Namespace='TargetID/Memory',
                MetricData=[
                    {
                        'MetricName': 'MemorySaveSuccess',
                        'Value': 1,
                        'Unit': 'Count'
                    },
                    {
                        'MetricName': 'MemorySaveLatency',
                        'Value': duration_ms,
                        'Unit': 'Milliseconds'
                    }
                ]
            )
        except Exception as metric_error:
            logger.warning(f"Failed to emit metrics: {metric_error}")
        
        return {
            'statusCode': 200,
            'message': 'Turn saved successfully'
        }
        
    except KeyError as e:
        logger.error(f"Missing required field: {e}")
        return {
            'statusCode': 400,
            'error': f'Missing required field: {str(e)}'
        }
        
    except Exception as e:
        logger.error(f"Failed to save to memory: {e}", exc_info=True)
        
        # Emit failure metric
        try:
            cloudwatch.put_metric_data(
                Namespace='TargetID/Memory',
                MetricData=[
                    {
                        'MetricName': 'MemorySaveFailure',
                        'Value': 1,
                        'Unit': 'Count'
                    }
                ]
            )
        except Exception as metric_error:
            logger.warning(f"Failed to emit failure metric: {metric_error}")
        
        # Log error but don't fail - memory save is non-critical
        return {
            'statusCode': 500,
            'error': str(e)
        }
