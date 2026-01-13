"""
Lambda function to get all events (conversation history) for a specific session.
Uses AgentCore Memory's list_events API.
"""

import json
import os
import logging
import time
import boto3
from bedrock_agentcore.memory import MemorySessionManager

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

def handler(event, context):
    """
    Get all events (conversation history) for a specific session.
    
    Expected event structure:
    {
        "requestContext": {
            "authorizer": {
                "claims": {
                    "sub": "user-cognito-sub-id"
                }
            }
        },
        "pathParameters": {
            "sessionId": "uuid"
        }
    }
    
    Returns:
    {
        "statusCode": 200,
        "body": {
            "events": [
                {
                    "eventId": "event-id",
                    "eventTimestamp": "ISO-8601",
                    "payload": [
                        {
                            "conversational": {
                                "content": {"text": "message"},
                                "role": "USER" | "ASSISTANT"
                            }
                        }
                    ]
                }
            ]
        }
    }
    """
    try:
        # Get user ID from Cognito authorizer
        user_id = event['requestContext']['authorizer']['claims']['sub']
        
        # Get session ID from path parameters
        session_id = event['pathParameters']['sessionId']
        
        logger.info(f"Fetching events for session {session_id}, user {user_id}")
        
        start_time = time.time()
        
        # Fetch events for this session
        events = memory_manager.list_events(
            actor_id=user_id,
            session_id=session_id,
            max_results=1000,
            include_payload=True
        )
        
        # Transform to response format and filter out metadata events
        event_list = []
        for evt in events:
            # Check if this is a metadata event (research name)
            is_metadata = False
            if evt.get('payload'):
                for payload_item in evt.get('payload', []):
                    if payload_item.get('conversational'):
                        content = payload_item['conversational'].get('content', {}).get('text', '')
                        if content.startswith('__RESEARCH_NAME__:'):
                            is_metadata = True
                            break
            
            # Skip metadata events
            if is_metadata:
                continue
            
            # Convert datetime to ISO-8601 string if present
            event_timestamp = evt.get('eventTimestamp')
            if event_timestamp and hasattr(event_timestamp, 'isoformat'):
                event_timestamp = event_timestamp.isoformat()
            
            event_list.append({
                'eventId': evt.get('eventId'),
                'eventTimestamp': event_timestamp,
                'payload': evt.get('payload', [])
            })
        
        # Calculate duration
        duration_ms = (time.time() - start_time) * 1000
        
        logger.info(f"Found {len(event_list)} events for session {session_id} in {duration_ms:.2f}ms")
        
        # Emit metrics
        try:
            cloudwatch.put_metric_data(
                Namespace='TargetID/Memory',
                MetricData=[
                    {
                        'MetricName': 'ConversationHistoryLoaded',
                        'Value': 1,
                        'Unit': 'Count'
                    },
                    {
                        'MetricName': 'MemoryRetrievalLatency',
                        'Value': duration_ms,
                        'Unit': 'Milliseconds'
                    }
                ]
            )
        except Exception as metric_error:
            logger.warning(f"Failed to emit metrics: {metric_error}")
        
        return {
            'statusCode': 200,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*',
                'Access-Control-Allow-Headers': 'Content-Type,Authorization',
                'Access-Control-Allow-Methods': 'GET,OPTIONS'
            },
            'body': json.dumps({
                'events': event_list
            })
        }
        
    except KeyError as e:
        logger.error(f"Missing required field: {e}")
        return {
            'statusCode': 400,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*'
            },
            'body': json.dumps({
                'error': 'Bad Request',
                'message': f'Missing required field: {str(e)}'
            })
        }
        
    except Exception as e:
        logger.error(f"Error fetching events: {e}", exc_info=True)
        return {
            'statusCode': 500,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*'
            },
            'body': json.dumps({
                'error': 'Internal Server Error',
                'message': 'Failed to fetch conversation history'
            })
        }
