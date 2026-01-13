"""
Lambda function to automatically delete research sessions older than 30 days.

This function is triggered by EventBridge Scheduler (daily) and:
1. Lists all users from Cognito User Pool
2. For each user, lists their sessions from AgentCore Memory
3. Checks the age of each session based on lastEventTimestamp
4. Deletes sessions older than retention period by removing all their events
"""

import json
import os
import logging
from datetime import datetime, timezone, timedelta
from dateutil import parser
import boto3
from bedrock_agentcore.memory import MemorySessionManager

# Configure logging
logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Initialize clients
cognito = boto3.client('cognito-idp')
memory_id = os.environ.get('AGENTCORE_MEMORY_ID')
user_pool_id = os.environ.get('USER_POOL_ID')
region = os.environ.get('AWS_REGION', 'us-east-1')
retention_days = int(os.environ.get('RETENTION_DAYS', '30'))

if not memory_id:
    raise ValueError("AGENTCORE_MEMORY_ID environment variable is required")
if not user_pool_id:
    raise ValueError("USER_POOL_ID environment variable is required")

memory_manager = MemorySessionManager(
    memory_id=memory_id,
    region_name=region
)

def handler(event, context):
    """
    Cleanup old research sessions from AgentCore Memory across all users.
    
    Triggered by EventBridge Scheduler on a daily schedule.
    
    Returns:
    {
        "statusCode": 200,
        "body": {
            "message": "Cleanup completed",
            "usersProcessed": int,
            "sessionsChecked": int,
            "sessionsDeleted": int,
            "eventsDeleted": int
        }
    }
    """
    try:
        logger.info(f"Starting cleanup of sessions older than {retention_days} days across all users")
        
        # Calculate cutoff date
        cutoff_date = datetime.now(timezone.utc) - timedelta(days=retention_days)
        logger.info(f"Cutoff date: {cutoff_date.isoformat()}")
        
        # Step 1: Get all users from Cognito User Pool
        logger.info(f"Enumerating users from Cognito User Pool: {user_pool_id}")
        user_ids = []
        pagination_token = None
        
        while True:
            if pagination_token:
                response = cognito.list_users(
                    UserPoolId=user_pool_id,
                    PaginationToken=pagination_token
                )
            else:
                response = cognito.list_users(
                    UserPoolId=user_pool_id
                )
            
            # Extract user IDs (sub attribute)
            for user in response.get('Users', []):
                for attr in user.get('Attributes', []):
                    if attr['Name'] == 'sub':
                        user_ids.append(attr['Value'])
                        break
            
            # Check for more pages
            pagination_token = response.get('PaginationToken')
            if not pagination_token:
                break
        
        logger.info(f"Found {len(user_ids)} users in Cognito")
        
        if not user_ids:
            logger.warning("No users found in Cognito User Pool")
            return {
                'statusCode': 200,
                'body': json.dumps({
                    'message': 'No users found',
                    'usersProcessed': 0,
                    'sessionsChecked': 0,
                    'sessionsDeleted': 0,
                    'eventsDeleted': 0
                })
            }
        
        # Step 2: Process each user's sessions
        sessions_checked = 0
        sessions_deleted = 0
        events_deleted = 0
        
        for user_id in user_ids:
            try:
                logger.info(f"Processing user: {user_id}")
                
                # List all sessions for this user
                sessions = memory_manager.list_actor_sessions(actor_id=user_id)
                logger.info(f"Found {len(sessions)} sessions for user {user_id}")
                
                for session in sessions:
                    sessions_checked += 1
                    session_id = session.get('sessionId')
                    
                    # Get last event timestamp
                    last_event_timestamp = session.get('lastEventTimestamp') or session.get('last_event_timestamp')
                    
                    if not last_event_timestamp:
                        logger.warning(f"Session {session_id} has no lastEventTimestamp, skipping")
                        continue
                    
                    # Parse timestamp (handle both datetime objects and strings)
                    if isinstance(last_event_timestamp, str):
                        last_event_date = parser.parse(last_event_timestamp)
                    else:
                        last_event_date = last_event_timestamp
                    
                    # Ensure timezone aware
                    if last_event_date.tzinfo is None:
                        last_event_date = last_event_date.replace(tzinfo=timezone.utc)
                    
                    # Check if session is old enough to delete
                    if last_event_date < cutoff_date:
                        logger.info(f"Deleting old session {session_id} (last updated: {last_event_date.isoformat()})")
                        deleted_events = cleanup_session(user_id, session_id)
                        sessions_deleted += 1
                        events_deleted += deleted_events
                    else:
                        logger.debug(f"Session {session_id} is recent (last updated: {last_event_date.isoformat()}), keeping")
                
            except Exception as e:
                logger.error(f"Error processing user {user_id}: {e}", exc_info=True)
                continue
        
        logger.info(f"Cleanup completed: checked {sessions_checked}, deleted {sessions_deleted} sessions ({events_deleted} events)")
        
        return {
            'statusCode': 200,
            'body': json.dumps({
                'message': 'Cleanup completed successfully',
                'sessionsChecked': sessions_checked,
                'sessionsDeleted': sessions_deleted,
                'eventsDeleted': events_deleted,
                'usersProcessed': len(user_ids)
            })
        }
        
    except Exception as e:
        logger.error(f"Error during cleanup: {e}", exc_info=True)
        return {
            'statusCode': 500,
            'body': json.dumps({
                'error': 'Internal Server Error',
                'message': f'Failed to cleanup old sessions: {str(e)}'
            })
        }


def cleanup_session(user_id: str, session_id: str) -> int:
    """
    Delete all events in a session.
    
    Args:
        user_id: The actor/user ID
        session_id: The session ID to delete
        
    Returns:
        Number of events deleted
    """
    try:
        events = memory_manager.list_events(
            actor_id=user_id,
            session_id=session_id,
            max_results=1000,
            include_payload=False
        )
        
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
        
        logger.info(f"Deleted {deleted_count} events from session {session_id}")
        return deleted_count
        
    except Exception as e:
        logger.error(f"Error cleaning up session {session_id}: {e}")
        return 0
