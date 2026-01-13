"""
Lambda function to delete a research session from AgentCore Memory.
Also deletes the archived PDF from S3 if it exists.
"""

import json
import os
import logging
import boto3
from botocore.exceptions import ClientError
from bedrock_agentcore.memory import MemorySessionManager

# Configure logging
logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Initialize memory manager
memory_id = os.environ.get('AGENTCORE_MEMORY_ID')
region = os.environ.get('AWS_REGION', 'us-east-1')  # Automatically provided by Lambda
s3_bucket = os.environ.get('ARCHIVE_BUCKET_NAME')

if not memory_id:
    raise ValueError("AGENTCORE_MEMORY_ID environment variable is required")

memory_manager = MemorySessionManager(
    memory_id=memory_id,
    region_name=region
)

# Initialize S3 client if bucket is configured
s3_client = None
if s3_bucket:
    s3_client = boto3.client('s3', region_name=region)

def handler(event, context):
    """
    Delete a research session from AgentCore Memory.
    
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
        "statusCode": 200 | 403 | 404 | 500,
        "body": {
            "message": "Session deleted successfully" | error message
        }
    }
    """
    try:
        # Get user ID from Cognito authorizer
        user_id = event['requestContext']['authorizer']['claims']['sub']
        
        # Get session ID from path parameters
        session_id = event['pathParameters']['sessionId']
        
        logger.info(f"Deleting session {session_id} for user {user_id}")
        
        # Verify the session belongs to this user by checking if it exists
        try:
            sessions = memory_manager.list_actor_sessions(actor_id=user_id)
            session_exists = any(s.get('sessionId') == session_id for s in sessions)
            
            if not session_exists:
                logger.warning(f"Session {session_id} not found for user {user_id}")
                return {
                    'statusCode': 404,
                    'headers': {
                        'Content-Type': 'application/json',
                        'Access-Control-Allow-Origin': '*',
                        'Access-Control-Allow-Headers': 'Content-Type,Authorization',
                        'Access-Control-Allow-Methods': 'DELETE,OPTIONS'
                    },
                    'body': json.dumps({
                        'error': 'Not Found',
                        'message': 'Session not found or does not belong to this user'
                    })
                }
        except Exception as e:
            logger.error(f"Error verifying session ownership: {e}")
            # Continue with deletion attempt anyway
        
        # Delete the session
        # Note: AgentCore Memory doesn't have a direct delete_session method
        # We need to delete all events in the session
        try:
            events = memory_manager.list_events(
                actor_id=user_id,
                session_id=session_id,
                max_results=1000,
                include_payload=False
            )
            
            logger.info(f"Found {len(events)} events to delete for session {session_id}")
            
            # Delete each event
            deleted_count = 0
            for event in events:
                event_id = event.get('eventId')
                if event_id:
                    try:
                        memory_manager.delete_event(
                            actor_id=user_id,
                            session_id=session_id,
                            event_id=event_id
                        )
                        deleted_count += 1
                    except Exception as e:
                        logger.warning(f"Failed to delete event {event_id}: {e}")
            
            logger.info(f"Successfully deleted {deleted_count} events from session {session_id}")
            
            # Delete archived PDF from S3 if it exists
            pdf_deleted = False
            if s3_client and s3_bucket:
                s3_key = f"archived-sessions/{user_id}/{session_id}.pdf"
                try:
                    s3_client.delete_object(Bucket=s3_bucket, Key=s3_key)
                    logger.info(f"✅ Deleted archived PDF: s3://{s3_bucket}/{s3_key}")
                    pdf_deleted = True
                except ClientError as e:
                    if e.response['Error']['Code'] == 'NoSuchKey':
                        logger.info(f"No archived PDF found at s3://{s3_bucket}/{s3_key}")
                    else:
                        logger.warning(f"Failed to delete archived PDF: {e}")
                except Exception as e:
                    logger.warning(f"Error deleting archived PDF: {e}")
            
            # Verify deletion by checking if any events remain
            remaining_events = memory_manager.list_events(
                actor_id=user_id,
                session_id=session_id,
                max_results=10,
                include_payload=False
            )
            
            if len(remaining_events) > 0:
                logger.warning(f"⚠️ Session {session_id} still has {len(remaining_events)} events after deletion!")
            else:
                logger.info(f"✅ Verified: Session {session_id} has no remaining events")
            
            return {
                'statusCode': 200,
                'headers': {
                    'Content-Type': 'application/json',
                    'Access-Control-Allow-Origin': '*',
                    'Access-Control-Allow-Headers': 'Content-Type,Authorization',
                    'Access-Control-Allow-Methods': 'DELETE,OPTIONS'
                },
                'body': json.dumps({
                    'message': 'Session deleted successfully',
                    'deletedEvents': deleted_count,
                    'remainingEvents': len(remaining_events),
                    'pdfDeleted': pdf_deleted
                })
            }
            
        except Exception as e:
            logger.error(f"Error deleting session events: {e}")
            return {
                'statusCode': 500,
                'headers': {
                    'Content-Type': 'application/json',
                    'Access-Control-Allow-Origin': '*'
                },
                'body': json.dumps({
                    'error': 'Internal Server Error',
                    'message': f'Failed to delete session: {str(e)}'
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
        logger.error(f"Error deleting session: {e}", exc_info=True)
        return {
            'statusCode': 500,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*'
            },
            'body': json.dumps({
                'error': 'Internal Server Error',
                'message': 'Failed to delete research session'
            })
        }
