"""
SSM Parameter Store helper module for secure API key retrieval.

This module provides functions to retrieve API keys from AWS Systems Manager
Parameter Store with caching and proper error handling.
"""

import os
import boto3
from functools import lru_cache

# Initialize SSM client
ssm_client = boto3.client('ssm')


@lru_cache(maxsize=10)
def get_api_key(parameter_name: str) -> str:
    """
    Retrieve API key from SSM Parameter Store with caching.
    
    Args:
        parameter_name: SSM parameter path
        
    Returns:
        Decrypted API key value
        
    Raises:
        ValueError: If parameter not found or cannot be decrypted
    """
    try:
        response = ssm_client.get_parameter(
            Name=parameter_name,
            WithDecryption=True
        )
        return response['Parameter']['Value']
    except ssm_client.exceptions.ParameterNotFound:
        raise ValueError(
            f"API key not found in SSM Parameter Store: {parameter_name}. "
            f"Please configure using: aws ssm put-parameter --name {parameter_name} "
            f"--value YOUR_API_KEY --type SecureString"
        )
    except ssm_client.exceptions.AccessDeniedException:
        raise ValueError(
            f"Lambda function does not have permission to read SSM parameter: {parameter_name}. "
            f"Ensure the Lambda execution role has ssm:GetParameter and kms:Decrypt permissions."
        )
    except Exception as e:
        raise ValueError(f"Failed to retrieve API key from SSM: {str(e)}")


def get_uspto_api_key() -> str:
    """Get USPTO API key from SSM Parameter Store."""
    param_name = os.environ.get('USPTO_API_KEY_PARAM', '/gateways/database-gateway/api-keys/uspto')
    return get_api_key(param_name)
