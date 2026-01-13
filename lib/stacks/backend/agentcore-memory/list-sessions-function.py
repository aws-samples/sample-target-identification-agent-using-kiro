"""
Lambda function to list all research sessions for the authenticated user.
Uses AgentCore Memory's list_actor_sessions API.
"""

import json
import os
import logging
from datetime import datetime, timezone
from bedrock_agentcore.memory import MemorySessionManager

# Configure logging
logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Initialize memory manager
memory_id = os.environ.get("AGENTCORE_MEMORY_ID")
region = os.environ.get("AWS_REGION")  # Automatically provided by Lambda

if not memory_id:
    raise ValueError("AGENTCORE_MEMORY_ID environment variable is required")

memory_manager = MemorySessionManager(memory_id=memory_id, region_name=region)


def handler(event, context):
    """
    List all research sessions for the authenticated user.

    Expected event structure:
    {
        "requestContext": {
            "authorizer": {
                "claims": {
                    "sub": "user-cognito-sub-id"
                }
            }
        }
    }

    Returns:
    {
        "statusCode": 200,
        "body": {
            "sessions": [
                {
                    "sessionId": "uuid",
                    "actorId": "user-id",
                    "firstEventTimestamp": "ISO-8601",
                    "lastEventTimestamp": "ISO-8601",
                    "eventCount": 10
                }
            ]
        }
    }
    """
    try:
        # Get user ID from Cognito authorizer
        user_id = event["requestContext"]["authorizer"]["claims"]["sub"]
        logger.info(f"Listing sessions for user: {user_id}")

        # List sessions for this actor
        sessions = memory_manager.list_actor_sessions(actor_id=user_id)

        logger.info(f"Found {len(sessions)} sessions from AgentCore Memory")

        # Transform to response format
        session_list = []
        for session in sessions:
            session_id = session.get("sessionId")

            # Get timestamps by fetching events for this session
            first_timestamp = None
            last_timestamp = None

            research_name = None

            try:
                # Fetch events to get timestamps and research name
                events = memory_manager.list_events(
                    actor_id=user_id,
                    session_id=session_id,
                    max_results=1000,
                    include_payload=True,  # Need payload to extract research name
                )

                if events and len(events) > 0:
                    # Sort events by timestamp to ensure correct ordering
                    # (oldest first, newest last)
                    sorted_events = sorted(
                        events,
                        key=lambda e: e.get("eventTimestamp")
                        or datetime.min.replace(tzinfo=timezone.utc),
                    )

                    # First event timestamp (oldest)
                    first_event = sorted_events[0]
                    first_timestamp = first_event.get("eventTimestamp")
                    if first_timestamp and hasattr(first_timestamp, "isoformat"):
                        first_timestamp = first_timestamp.isoformat()

                    # Last event timestamp (newest)
                    last_event = sorted_events[-1]
                    last_timestamp = last_event.get("eventTimestamp")
                    if last_timestamp and hasattr(last_timestamp, "isoformat"):
                        last_timestamp = last_timestamp.isoformat()

                    # Extract research name, status, and archive info from ANY event
                    # Research name is stored as "__RESEARCH_NAME__:Name" in a separate event
                    # Status is stored as "__SESSION_STATUS__:status" in a separate event
                    # Archive PDF is stored as "__ARCHIVED_PDF__:s3-key" in a separate event
                    session_status = "in_progress"  # Default status
                    archived_pdf_key = None
                    
                    for event in events:
                        if event.get("payload"):
                            for payload_item in event.get("payload", []):
                                if payload_item.get("conversational"):
                                    content = (
                                        payload_item["conversational"]
                                        .get("content", {})
                                        .get("text", "")
                                    )
                                    if content.startswith("__RESEARCH_NAME__:"):
                                        research_name = content.replace(
                                            "__RESEARCH_NAME__:", "", 1
                                        )
                                        logger.info(
                                            f"✅ Found research name for session {session_id}: {research_name}"
                                        )
                                    elif content.startswith("__SESSION_STATUS__:"):
                                        session_status = content.replace(
                                            "__SESSION_STATUS__:", "", 1
                                        )
                                        logger.info(
                                            f"✅ Found status for session {session_id}: {session_status}"
                                        )
                                    elif content.startswith("__ARCHIVED_PDF__:"):
                                        archived_pdf_key = content.replace(
                                            "__ARCHIVED_PDF__:", "", 1
                                        )
                                        logger.info(
                                            f"✅ Found archived PDF for session {session_id}: {archived_pdf_key}"
                                        )

                    if not research_name:
                        logger.info(
                            f"❌ No research name found for session {session_id}"
                        )

                    logger.info(
                        f"Session {session_id}: first={first_timestamp}, last={last_timestamp}, events={len(events)}, name={research_name}, status={session_status}"
                    )
                else:
                    # Skip sessions with no events (deleted sessions)
                    logger.info(
                        f"Skipping session {session_id} - no events (likely deleted)"
                    )
                    continue

            except Exception as e:
                logger.error(f"Error fetching events for session {session_id}: {e}")
                # Skip sessions that error out
                continue

            session_list.append(
                {
                    "sessionId": session_id,
                    "actorId": session.get("actorId"),
                    "firstEventTimestamp": first_timestamp,
                    "lastEventTimestamp": last_timestamp,
                    "eventCount": session.get("eventCount", 0),
                    "researchName": research_name,  # Include research name if found
                    "status": session_status,  # Include session status
                    "archivedPdfKey": archived_pdf_key,  # Include PDF key if archived
                }
            )

        logger.info(f"Returning {len(session_list)} sessions with timestamps")

        return {
            "statusCode": 200,
            "headers": {
                "Content-Type": "application/json",
                "Access-Control-Allow-Origin": "*",
                "Access-Control-Allow-Headers": "Content-Type,Authorization",
                "Access-Control-Allow-Methods": "GET,OPTIONS",
            },
            "body": json.dumps({"sessions": session_list}),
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
        logger.error(f"Error listing sessions: {e}", exc_info=True)
        return {
            "statusCode": 500,
            "headers": {
                "Content-Type": "application/json",
                "Access-Control-Allow-Origin": "*",
            },
            "body": json.dumps(
                {
                    "error": "Internal Server Error",
                    "message": "Failed to list research sessions",
                }
            ),
        }
