"""
Lambda function to update research session status (e.g., mark as complete).
Uses AgentCore Memory to store status as a special metadata event.
"""

import json
import os
import logging
from bedrock_agentcore.memory import MemorySessionManager
from bedrock_agentcore.memory.constants import MessageRole, ConversationalMessage

# Configure logging
logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Initialize memory manager
memory_id = os.environ.get("AGENTCORE_MEMORY_ID")
region = os.environ.get("AWS_REGION", "us-east-1")

if not memory_id:
    raise ValueError("AGENTCORE_MEMORY_ID environment variable is required")

memory_manager = MemorySessionManager(memory_id=memory_id, region_name=region)


def handler(event, context):
    """
    Update research session status.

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
        },
        "body": "{\"status\": \"completed\"}"
    }

    Returns:
    {
        "statusCode": 200,
        "body": {
            "message": "Status updated successfully"
        }
    }
    """
    try:
        # Get user ID from Cognito authorizer
        user_id = event["requestContext"]["authorizer"]["claims"]["sub"]
        
        # Get session ID from path parameters
        session_id = event["pathParameters"]["sessionId"]
        
        # Parse request body
        body = json.loads(event.get("body", "{}"))
        status = body.get("status")
        
        if not status:
            return {
                "statusCode": 400,
                "headers": {
                    "Content-Type": "application/json",
                    "Access-Control-Allow-Origin": "*",
                },
                "body": json.dumps({
                    "error": "Bad Request",
                    "message": "Status field is required"
                }),
            }
        
        # Validate status value
        valid_statuses = ["in_progress", "completed"]
        if status not in valid_statuses:
            return {
                "statusCode": 400,
                "headers": {
                    "Content-Type": "application/json",
                    "Access-Control-Allow-Origin": "*",
                },
                "body": json.dumps({
                    "error": "Bad Request",
                    "message": f"Invalid status. Must be one of: {', '.join(valid_statuses)}"
                }),
            }
        
        logger.info(f"Updating status for session {session_id} to {status}")
        
        # Create memory session
        user_session = memory_manager.create_memory_session(
            actor_id=user_id,
            session_id=session_id
        )
        
        # Save status as a special metadata message
        # This will be filtered out when displaying conversation history
        user_session.add_turns(
            messages=[
                ConversationalMessage(
                    f"__SESSION_STATUS__:{status}", 
                    MessageRole.ASSISTANT
                )
            ]
        )
        
        logger.info(f"Successfully updated status for session {session_id} to {status}")
        
        return {
            "statusCode": 200,
            "headers": {
                "Content-Type": "application/json",
                "Access-Control-Allow-Origin": "*",
                "Access-Control-Allow-Headers": "Content-Type,Authorization",
                "Access-Control-Allow-Methods": "PUT,OPTIONS",
            },
            "body": json.dumps({
                "message": "Status updated successfully",
                "sessionId": session_id,
                "status": status
            }),
        }

    except KeyError as e:
        logger.error(f"Missing required field: {e}")
        return {
            "statusCode": 400,
            "headers": {
                "Content-Type": "application/json",
                "Access-Control-Allow-Origin": "*",
            },
            "body": json.dumps(
                {"error": "Bad Request", "message": f"Missing required field: {str(e)}"}
            ),
        }

    except Exception as e:
        logger.error(f"Error updating session status: {e}", exc_info=True)
        return {
            "statusCode": 500,
            "headers": {
                "Content-Type": "application/json",
                "Access-Control-Allow-Origin": "*",
            },
            "body": json.dumps(
                {
                    "error": "Internal Server Error",
                    "message": "Failed to update session status",
                }
            ),
        }
