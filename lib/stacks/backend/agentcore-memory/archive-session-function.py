"""
Lambda function to archive a completed research session.
When a session is marked as complete:
1. Fetch all conversation history
2. Generate a PDF document
3. Upload to S3
4. Delete all memory events
5. Store PDF reference as final metadata event
"""

import json
import os
import logging
from datetime import datetime, timezone
from io import BytesIO
import boto3
from bedrock_agentcore.memory import MemorySessionManager
from bedrock_agentcore.memory.constants import MessageRole, ConversationalMessage
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak
from reportlab.lib.enums import TA_LEFT, TA_RIGHT

# Configure logging
logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Initialize clients
memory_id = os.environ.get("AGENTCORE_MEMORY_ID")
region = os.environ.get("AWS_REGION", "us-east-1")
s3_bucket = os.environ.get("ARCHIVE_BUCKET_NAME")

if not memory_id:
    raise ValueError("AGENTCORE_MEMORY_ID environment variable is required")
if not s3_bucket:
    raise ValueError("ARCHIVE_BUCKET_NAME environment variable is required")

memory_manager = MemorySessionManager(memory_id=memory_id, region_name=region)
s3_client = boto3.client('s3', region_name=region)


def generate_pdf(session_id: str, research_name: str, messages: list) -> BytesIO:
    """
    Generate a PDF document from conversation messages.
    
    Args:
        session_id: Session UUID
        research_name: Name of the research
        messages: List of message dicts with role, content, timestamp
    
    Returns:
        BytesIO buffer containing the PDF
    """
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter,
                           rightMargin=60, leftMargin=60,
                           topMargin=60, bottomMargin=60)
    
    # Container for the 'Flowable' objects
    elements = []
    
    # Define styles
    styles = getSampleStyleSheet()
    
    # Title style
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=20,
        textColor='#000716',
        spaceAfter=12,
        spaceBefore=0,
        alignment=TA_LEFT,
        fontName='Helvetica-Bold'
    )
    
    # Metadata style
    meta_style = ParagraphStyle(
        'MetaStyle',
        parent=styles['Normal'],
        fontSize=9,
        textColor='#5f6b7a',
        spaceAfter=4,
        leading=12
    )
    
    # User message label style
    user_label_style = ParagraphStyle(
        'UserLabelStyle',
        parent=styles['Normal'],
        fontSize=10,
        textColor='#232f3e',
        spaceAfter=6,
        fontName='Helvetica-Bold'
    )
    
    # Assistant message label style
    assistant_label_style = ParagraphStyle(
        'AssistantLabelStyle',
        parent=styles['Normal'],
        fontSize=10,
        textColor='#7c3aed',
        spaceAfter=6,
        fontName='Helvetica-Bold'
    )
    
    # User message content style
    user_content_style = ParagraphStyle(
        'UserContentStyle',
        parent=styles['Normal'],
        fontSize=10,
        textColor='#000716',
        spaceAfter=20,
        leftIndent=0,
        leading=15
    )
    
    # Assistant message content style
    assistant_content_style = ParagraphStyle(
        'AssistantContentStyle',
        parent=styles['Normal'],
        fontSize=10,
        textColor='#000716',
        spaceAfter=20,
        leftIndent=0,
        leading=15
    )
    
    # Add title
    elements.append(Paragraph(research_name or "Research Session", title_style))
    elements.append(Spacer(1, 0.1*inch))
    
    # Add metadata
    elements.append(Paragraph(f"<b>Session ID:</b> {session_id}", meta_style))
    elements.append(Paragraph(f"<b>Archived:</b> {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}", meta_style))
    elements.append(Paragraph(f"<b>Total Messages:</b> {len(messages)}", meta_style))
    elements.append(Spacer(1, 0.4*inch))
    
    # Add messages
    for i, msg in enumerate(messages):
        # Add role label with timestamp
        role_label = "User" if msg['role'] == 'user' else "AI Research Assistant"
        timestamp = datetime.fromisoformat(msg['timestamp'].replace('Z', '+00:00')).strftime('%H:%M:%S')
        
        label_style = user_label_style if msg['role'] == 'user' else assistant_label_style
        elements.append(Paragraph(f"{role_label} • {timestamp}", label_style))
        
        # Process content - escape HTML and preserve formatting
        content = msg['content']
        # Escape HTML special characters first
        content = content.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
        
        # Simple markdown conversion - handle bold
        import re
        # Convert **text** to <b>text</b>
        content = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', content)
        # Convert *text* to <i>text</i> (but not ** which was already handled)
        content = re.sub(r'(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)', r'<i>\1</i>', content)
        
        # Preserve line breaks and paragraphs
        content = content.replace('\n\n', '<br/><br/>')
        content = content.replace('\n', '<br/>')
        
        # Add message content
        content_style = user_content_style if msg['role'] == 'user' else assistant_content_style
        elements.append(Paragraph(content, content_style))
        elements.append(Spacer(1, 0.2*inch))
    
    # Build PDF
    doc.build(elements)
    buffer.seek(0)
    return buffer


def handler(event, context):
    """
    Archive a completed research session.
    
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
            "message": "Session archived successfully",
            "pdfUrl": "s3://bucket/path/to/file.pdf"
        }
    }
    """
    try:
        # Get user ID from Cognito authorizer
        user_id = event["requestContext"]["authorizer"]["claims"]["sub"]
        
        # Get session ID from path parameters
        session_id = event["pathParameters"]["sessionId"]
        
        logger.info(f"Archiving session {session_id} for user {user_id}")
        
        # Fetch all events for this session
        events = memory_manager.list_events(
            actor_id=user_id,
            session_id=session_id,
            max_results=1000,
            include_payload=True
        )
        
        if not events or len(events) == 0:
            return {
                "statusCode": 404,
                "headers": {
                    "Content-Type": "application/json",
                    "Access-Control-Allow-Origin": "*",
                },
                "body": json.dumps({
                    "error": "Not Found",
                    "message": "Session not found or already archived"
                }),
            }
        
        # Sort events by timestamp
        sorted_events = sorted(
            events,
            key=lambda e: e.get("eventTimestamp") or datetime.min.replace(tzinfo=timezone.utc)
        )
        
        # Extract messages and metadata
        messages = []
        research_name = None
        
        for event in sorted_events:
            if event.get("payload"):
                for payload_item in event.get("payload", []):
                    if payload_item.get("conversational"):
                        content = payload_item["conversational"].get("content", {}).get("text", "")
                        
                        # Extract research name
                        if content.startswith("__RESEARCH_NAME__:"):
                            research_name = content.replace("__RESEARCH_NAME__:", "", 1)
                            continue
                        
                        # Skip status metadata
                        if content.startswith("__SESSION_STATUS__:"):
                            continue
                        
                        # Skip archive metadata
                        if content.startswith("__ARCHIVED_PDF__:"):
                            continue
                        
                        # Add regular message
                        role = payload_item["conversational"].get("role", "").lower()
                        timestamp = event.get("eventTimestamp")
                        if hasattr(timestamp, "isoformat"):
                            timestamp = timestamp.isoformat()
                        
                        messages.append({
                            "role": role,
                            "content": content,
                            "timestamp": timestamp
                        })
        
        if not messages:
            return {
                "statusCode": 400,
                "headers": {
                    "Content-Type": "application/json",
                    "Access-Control-Allow-Origin": "*",
                },
                "body": json.dumps({
                    "error": "Bad Request",
                    "message": "No conversation messages found in session"
                }),
            }
        
        logger.info(f"Found {len(messages)} messages to archive")
        
        # Generate PDF
        pdf_buffer = generate_pdf(session_id, research_name, messages)
        
        # Upload to S3
        s3_key = f"archived-sessions/{user_id}/{session_id}.pdf"
        s3_client.put_object(
            Bucket=s3_bucket,
            Key=s3_key,
            Body=pdf_buffer.getvalue(),
            ContentType='application/pdf',
            Metadata={
                'session-id': session_id,
                'user-id': user_id,
                'research-name': research_name or '',
                'archived-at': datetime.now(timezone.utc).isoformat()
            }
        )
        
        logger.info(f"Uploaded PDF to s3://{s3_bucket}/{s3_key}")
        
        # Delete all memory events
        logger.info(f"Deleting {len(events)} memory events")
        for event in events:
            event_id = event.get("eventId")
            if event_id:
                try:
                    memory_manager.delete_event(
                        actor_id=user_id,
                        session_id=session_id,
                        event_id=event_id
                    )
                except Exception as e:
                    logger.warning(f"Failed to delete event {event_id}: {e}")
        
        # Create final metadata event with PDF reference
        user_session = memory_manager.create_memory_session(
            actor_id=user_id,
            session_id=session_id
        )
        
        user_session.add_turns(
            messages=[
                ConversationalMessage(
                    f"__ARCHIVED_PDF__:{s3_key}",
                    MessageRole.ASSISTANT
                ),
                ConversationalMessage(
                    f"__RESEARCH_NAME__:{research_name or 'Research Session'}",
                    MessageRole.ASSISTANT
                ),
                ConversationalMessage(
                    f"__SESSION_STATUS__:completed",
                    MessageRole.ASSISTANT
                )
            ]
        )
        
        logger.info(f"Successfully archived session {session_id}")
        
        return {
            "statusCode": 200,
            "headers": {
                "Content-Type": "application/json",
                "Access-Control-Allow-Origin": "*",
                "Access-Control-Allow-Headers": "Content-Type,Authorization",
                "Access-Control-Allow-Methods": "POST,OPTIONS",
            },
            "body": json.dumps({
                "message": "Session archived successfully",
                "sessionId": session_id,
                "pdfKey": s3_key,
                "pdfUrl": f"s3://{s3_bucket}/{s3_key}"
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
            "body": json.dumps({
                "error": "Bad Request",
                "message": f"Missing required field: {str(e)}"
            }),
        }
    
    except Exception as e:
        logger.error(f"Error archiving session: {e}", exc_info=True)
        return {
            "statusCode": 500,
            "headers": {
                "Content-Type": "application/json",
                "Access-Control-Allow-Origin": "*",
            },
            "body": json.dumps({
                "error": "Internal Server Error",
                "message": "Failed to archive session"
            }),
        }
