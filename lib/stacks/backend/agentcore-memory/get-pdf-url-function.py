"""
Lambda function to generate a presigned URL for an archived PDF.
"""

import json
import os
import logging
import boto3
from botocore.exceptions import ClientError

# Configure logging
logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Initialize S3 client
region = os.environ.get("AWS_REGION", "us-east-1")
s3_bucket = os.environ.get("ARCHIVE_BUCKET_NAME")

if not s3_bucket:
    raise ValueError("ARCHIVE_BUCKET_NAME environment variable is required")

s3_client = boto3.client('s3', region_name=region)


def handler(event, context):
    """
    Generate a presigned URL for an archived PDF.
    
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
            "url": "presigned-s3-url",
            "expiresIn": 3600
        }
    }
    """
    try:
        # Get user ID from Cognito authorizer
        user_id = event["requestContext"]["authorizer"]["claims"]["sub"]
        
        # Get session ID from path parameters
        session_id = event["pathParameters"]["sessionId"]
        
        # Construct S3 key
        s3_key = f"archived-sessions/{user_id}/{session_id}.pdf"
        
        logger.info(f"Generating presigned URL for s3://{s3_bucket}/{s3_key}")
        
        # Check if file exists
        try:
            s3_client.head_object(Bucket=s3_bucket, Key=s3_key)
        except ClientError as e:
            if e.response['Error']['Code'] == '404':
                return {
                    "statusCode": 404,
                    "headers": {
                        "Content-Type": "application/json",
                        "Access-Control-Allow-Origin": "*",
                    },
                    "body": json.dumps({
                        "error": "Not Found",
                        "message": "Archived PDF not found"
                    }),
                }
            raise
        
        # Generate presigned URL (valid for 1 hour)
        presigned_url = s3_client.generate_presigned_url(
            'get_object',
            Params={
                'Bucket': s3_bucket,
                'Key': s3_key
            },
            ExpiresIn=3600  # 1 hour
        )
        
        logger.info(f"Generated presigned URL for session {session_id}")
        
        return {
            "statusCode": 200,
            "headers": {
                "Content-Type": "application/json",
                "Access-Control-Allow-Origin": "*",
                "Access-Control-Allow-Headers": "Content-Type,Authorization",
                "Access-Control-Allow-Methods": "GET,OPTIONS",
            },
            "body": json.dumps({
                "url": presigned_url,
                "expiresIn": 3600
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
        logger.error(f"Error generating presigned URL: {e}", exc_info=True)
        return {
            "statusCode": 500,
            "headers": {
                "Content-Type": "application/json",
                "Access-Control-Allow-Origin": "*",
            },
            "body": json.dumps({
                "error": "Internal Server Error",
                "message": "Failed to generate presigned URL"
            }),
        }
