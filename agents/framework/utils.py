"""
Common utilities for agent framework

Provides reusable functions for configuration, observability, gateway connection,
and error handling that can be shared across all agents.
"""

import os
import logging
import boto3
import json
import requests
import time
import threading
from typing import List, Dict, Any, Tuple, Optional

# Observability imports
from aws_lambda_powertools import Logger, Tracer, Metrics
from aws_lambda_powertools.metrics import MetricUnit
from mcp.client.streamable_http import streamablehttp_client
from strands.tools.mcp.mcp_client import MCPClient

# Module-level cache for gateway connection and tools
_gateway_cache = {
    'client': None,
    'config': None,
    'tools': None,
    'tools_ttl': 0,  # TTL for tools cache
    'token': None,
    'token_expiry': 0
}
_gateway_lock = threading.Lock()

# Configuration for cache TTLs
TOOLS_CACHE_TTL = int(os.getenv('TOOLS_CACHE_TTL', '300'))  # 5 minutes default

# Module-level cached boto3 clients
_boto3_clients = {}
_boto3_lock = threading.Lock()

try:
    from bedrock_agentcore.observability import (
        AgentCoreTracer,
        AgentCoreMetrics,
        AgentCoreLogger
    )
except ImportError:
    # Fallback if AgentCore observability not available
    class MockObservability:
        def trace(self, name, **kwargs):
            from contextlib import contextmanager
            @contextmanager
            def mock_context():
                yield
            return mock_context()
        def error(self, msg, **kwargs):
            logging.error(msg)
    
    AgentCoreTracer = MockObservability
    AgentCoreMetrics = MockObservability
    AgentCoreLogger = MockObservability

# Configure logging with full exception traces for CloudWatch
log_level = os.environ.get('LOG_LEVEL', 'INFO').upper()
logging.basicConfig(
    level=getattr(logging, log_level, logging.INFO),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S',
)
logger = logging.getLogger(__name__)
logger.setLevel(getattr(logging, log_level, logging.INFO))


def setup_observability(agent_name: str) -> Tuple[Any, Any, Any, Any, Any, Any]:
    """
    Set up observability components for an agent
    
    Args:
        agent_name: Name of the agent for namespacing
        
    Returns:
        tuple: (tracer, metrics, observability_logger, agentcore_tracer, agentcore_metrics, agentcore_logger)
    """
    # Initialize observability components with proper configuration
    tracer = Tracer()
    metrics = Metrics(namespace=f"{agent_name.replace('_', '').replace('-', '')}")
    observability_logger = Logger()

    # Initialize AgentCore specific observability
    agentcore_tracer = AgentCoreTracer()
    agentcore_metrics = AgentCoreMetrics()
    agentcore_logger = AgentCoreLogger()
    
    logger.info(f"✅ Observability setup completed for agent: {agent_name}")
    
    return tracer, metrics, observability_logger, agentcore_tracer, agentcore_metrics, agentcore_logger

def _get_cached_boto3_client(service_name: str, region: str = None):
    """Get or create a cached boto3 client"""
    global _boto3_clients
    
    if region is None:
        region = os.environ.get('AWS_REGION', 'us-east-1')
    
    cache_key = f"{service_name}_{region}"
    
    if cache_key not in _boto3_clients:
        with _boto3_lock:
            if cache_key not in _boto3_clients:
                _boto3_clients[cache_key] = boto3.client(
                    service_name,
                    region_name=region,
                    config=boto3.session.Config(
                        connect_timeout=120,
                        read_timeout=900
                    )
                )
                logger.info(f"Created cached boto3 client for {service_name}")
    
    return _boto3_clients[cache_key]


def get_database_gateway_config() -> Dict[str, Any]:
    """
    Retrieve DatabaseGateway configuration with caching.
    
    Supports two configuration sources (in order of priority):
    1. Direct environment variables (AGENTCORE_GATEWAY_*) - set by CDK integration
    2. SSM Parameter Store fallback - for legacy deployments
    
    Returns:
        Dict[str, Any]: Gateway configuration with gateway_url, user_pool_id, client_id
    """
    global _gateway_cache
    
    # Check cache first
    if _gateway_cache['config'] is not None:
        logger.debug("Using cached DatabaseGateway config")
        return _gateway_cache['config']
    
    try:
        # Priority 1: Check for direct environment variables (CDK integration)
        gateway_url = os.environ.get('AGENTCORE_GATEWAY_URL')
        gateway_id = os.environ.get('AGENTCORE_GATEWAY_ID')
        user_pool_id = os.environ.get('AGENTCORE_GATEWAY_USER_POOL_ID')
        client_id = os.environ.get('AGENTCORE_GATEWAY_CLIENT_ID')
        
        if gateway_url and user_pool_id and client_id:
            logger.info("Using gateway configuration from environment variables (CDK integration)")
            gateway_config = {
                'gateway_url': gateway_url,
                'gateway_id': gateway_id,
                'user_pool_id': user_pool_id,
                'client_id': client_id,
                'auth_url': os.environ.get('AGENTCORE_GATEWAY_AUTH_URL', ''),
                'resource_server_id': os.environ.get('AGENTCORE_GATEWAY_RESOURCE_SERVER_ID', 'database-agentcore-gateway-id'),
                'oauth_domain': os.environ.get('AGENTCORE_GATEWAY_OAUTH_DOMAIN', ''),
            }
            
            # Cache the config
            _gateway_cache['config'] = gateway_config
            logger.info("✅ DatabaseGateway configuration loaded from environment variables and cached")
            return gateway_config
        
        # Priority 2: Fall back to SSM Parameter Store
        logger.info("Gateway env vars not found, falling back to SSM Parameter Store")
        ssm_client = _get_cached_boto3_client('ssm')
        
        parameter_name = os.environ.get('DATABASE_GATEWAY_PARAMETER_NAME', 'LambdaMcpServer-Database-Gateway')
        logger.info(f"Retrieving SSM parameter: {parameter_name}")
        
        response = ssm_client.get_parameter(Name=parameter_name)
        gateway_config = json.loads(response['Parameter']['Value'])
        
        # Validate required fields
        required_fields = ['gateway_url', 'user_pool_id', 'client_id']
        missing_fields = [field for field in required_fields if field not in gateway_config]
        
        if missing_fields:
            raise ValueError(f"DatabaseGateway configuration missing required fields: {missing_fields}")
        
        # Cache the config
        _gateway_cache['config'] = gateway_config
        logger.info("✅ DatabaseGateway configuration validated and cached from SSM")
        return gateway_config
        
    except Exception as e:
        logger.error(f"Failed to retrieve DatabaseGateway configuration: {e}", exc_info=True)
        raise


def get_database_gateway_token(gateway_config: Dict[str, Any]) -> str:
    """Get M2M access token for DatabaseGateway with caching (tokens valid for 1 hour)."""
    global _gateway_cache
    
    # Check if we have a valid cached token
    current_time = time.time()
    if _gateway_cache['token'] and _gateway_cache['token_expiry'] > current_time:
        logger.debug("Using cached OAuth token")
        return _gateway_cache['token']
    
    try:
        user_pool_id = gateway_config['user_pool_id']
        client_id = gateway_config['client_id']
        
        # Get region from user_pool_id (format: region_uniqueid) or environment
        region = user_pool_id.split('_')[0] if '_' in user_pool_id else os.environ.get('AWS_REGION', 'us-east-1')
        
        logger.info(f"Getting client secret for client: {client_id}")
        
        # Use cached Cognito client with correct region
        cognito_client = _get_cached_boto3_client('cognito-idp', region)
        
        client_response = cognito_client.describe_user_pool_client(
            UserPoolId=user_pool_id,
            ClientId=client_id
        )
        
        client_secret = client_response['UserPoolClient'].get('ClientSecret')
        if not client_secret:
            raise ValueError("Client secret not found - M2M client may not be properly configured")
        
        logger.info("✅ Client secret retrieved")
        
        # Get OAuth domain from config (set by CDK) or construct from user pool ID
        # The domain must be explicitly created in Cognito - it's not automatic
        oauth_domain = gateway_config.get('oauth_domain')
        if oauth_domain:
            # Use the domain prefix from CDK environment variable
            token_url = f"https://{oauth_domain}.auth.{region}.amazoncognito.com/oauth2/token"
        else:
            # Fallback: construct from user pool ID (requires domain to be pre-created)
            user_pool_domain = user_pool_id.replace("_", "").lower()
            token_url = f"https://{user_pool_domain}.auth.{region}.amazoncognito.com/oauth2/token"
        
        # Get resource server ID from config or use default
        resource_server_id = gateway_config.get('resource_server_id', 'database-agentcore-gateway-id')
        
        # Construct scope string from resource server ID
        scope_string = f"{resource_server_id}/gateway:read {resource_server_id}/gateway:write"
        
        headers = {"Content-Type": "application/x-www-form-urlencoded"}
        data = {
            "grant_type": "client_credentials",
            "client_id": client_id,
            "client_secret": client_secret,
            "scope": scope_string,
        }
        
        logger.info(f"Requesting OAuth token from: {token_url}")
        logger.debug(f"Using resource server: {resource_server_id}")
        logger.debug(f"Scopes: {scope_string}")
        
        # Make token request with timeout
        response = requests.post(
            token_url, 
            headers=headers, 
            data=data,
            timeout=10
        )
        response.raise_for_status()
        
        token_response = response.json()
        access_token = token_response.get("access_token")
        expires_in = token_response.get("expires_in", 3600)  # Default 1 hour
        
        if not access_token:
            raise ValueError("No access token received from Cognito")
        
        # Cache the token (expire 5 minutes early to be safe)
        _gateway_cache['token'] = access_token
        _gateway_cache['token_expiry'] = current_time + expires_in - 300
        
        logger.info(f"✅ OAuth token obtained and cached (expires in {expires_in}s)")
        return access_token
        
    except requests.exceptions.HTTPError as e:
        logger.error(f"Failed to get M2M token from Cognito - HTTP {e.response.status_code}: {e.response.text}", exc_info=True)
        raise
    except Exception as e:
        logger.error(f"Failed to get M2M token from Cognito: {e}", exc_info=True)
        raise


def create_gateway_client() -> tuple:
    """
    Create database gateway client with authentication and caching
    
    Returns:
        tuple: (mcp_client, gateway_config) for use in context manager
        
    Raises:
        Exception: If gateway connection setup fails
    """
    global _gateway_cache
    
    # Check if we have a cached client that's still valid
    if _gateway_cache['client'] is not None and _gateway_cache['config'] is not None:
        try:
            # Try to use cached client
            logger.debug("Using cached DatabaseGateway client")
            return _gateway_cache['client'], _gateway_cache['config']
        except Exception as e:
            logger.warning(f"Cached client invalid, recreating: {e}")
            _gateway_cache['client'] = None
    
    with _gateway_lock:
        # Double-check after acquiring lock
        if _gateway_cache['client'] is None:
            try:
                logger.info("Setting up DatabaseGateway connection...")
                
                # Get DatabaseGateway configuration (cached)
                gateway_config = get_database_gateway_config()
                logger.info("✅ DatabaseGateway config retrieved")
                
                # Get token (cached)
                token = get_database_gateway_token(gateway_config)
                logger.info("✅ DatabaseGateway token obtained")
                
                # Connect to DatabaseGateway
                gateway_endpoint = gateway_config['gateway_url']
                headers = {
                    "Authorization": f"Bearer {token}",
                    "Content-Type": "application/json",
                }
                
                logger.info(f"Setting up connection to DatabaseGateway: {gateway_endpoint}")
                
                # Create MCP client
                streamable_http_mcp_client = MCPClient(
                    lambda: streamablehttp_client(url=gateway_endpoint, headers=headers)
                )
                
                # Cache the client
                _gateway_cache['client'] = streamable_http_mcp_client
                _gateway_cache['config'] = gateway_config
                
                logger.info("✅ DatabaseGateway client created and cached")
                return streamable_http_mcp_client, gateway_config
                    
            except Exception as e:
                logger.error(f"DatabaseGateway connection setup failed: {e}", exc_info=True)
                raise
        else:
            return _gateway_cache['client'], _gateway_cache['config']


def get_gateway_tools_with_client(mcp_client) -> List[Any]:
    """
    Get tools from database gateway with TTL-based caching and pagination support
    
    Tools are cached for TOOLS_CACHE_TTL seconds (default 5 minutes) since
    they rarely change. This significantly reduces tool discovery overhead.
    
    This function implements pagination to retrieve ALL tools from the gateway,
    not just the first page. MCP list_tools is paginated, and without pagination
    handling, you would only get the first subset of tools.
    
    Args:
        mcp_client: Active MCP client within context manager
        
    Returns:
        List[Any]: Complete list of all tools from gateway across all pages
        
    Raises:
        Exception: If tool discovery fails
    """
    global _gateway_cache
    
    current_time = time.time()
    
    # Check if we have cached tools that are still valid
    if _gateway_cache['tools'] is not None and _gateway_cache['tools_ttl'] > current_time:
        remaining_ttl = int(_gateway_cache['tools_ttl'] - current_time)
        logger.debug(f"Using cached tools ({len(_gateway_cache['tools'])} tools, TTL: {remaining_ttl}s)")
        return _gateway_cache['tools']
    
    try:
        logger.info("Discovering tools from DatabaseGateway with pagination...")
        
        # Implement pagination to get ALL tools
        more_tools = True
        gateway_tools = []
        pagination_token = None
        page_count = 0
        
        while more_tools:
            page_count += 1
            logger.debug(f"Fetching tools page {page_count}" + (f" (token: {pagination_token[:20]}...)" if pagination_token else ""))
            
            # Get page of tools with pagination token
            tmp_tools = mcp_client.list_tools_sync(pagination_token=pagination_token)
            
            # Extract tools from the response
            if hasattr(tmp_tools, '__iter__') and not isinstance(tmp_tools, str):
                # If tmp_tools is iterable (list-like), extend our tools list
                gateway_tools.extend(tmp_tools)
                tools_in_page = len(list(tmp_tools))
            else:
                # If it's a single response object with tools
                tools_in_page = 1
                gateway_tools.append(tmp_tools)
            
            logger.debug(f"Page {page_count}: Retrieved {tools_in_page} tools")
            
            # Check if there are more pages
            if hasattr(tmp_tools, 'pagination_token'):
                if tmp_tools.pagination_token is None:
                    more_tools = False
                    logger.debug(f"No more pages - pagination complete")
                else:
                    more_tools = True
                    pagination_token = tmp_tools.pagination_token
                    logger.debug(f"More pages available, continuing pagination...")
            else:
                # No pagination support or no more pages
                more_tools = False
                logger.debug(f"No pagination token found - assuming single page")
        
        if not gateway_tools:
            logger.warning("No tools available from DatabaseGateway")
            raise ValueError("No tools available from DatabaseGateway")
        
        # Cache the tools with TTL
        _gateway_cache['tools'] = gateway_tools
        _gateway_cache['tools_ttl'] = current_time + TOOLS_CACHE_TTL
        
        logger.info(f"✅ Found {len(gateway_tools)} tools from DatabaseGateway across {page_count} page(s) (cached for {TOOLS_CACHE_TTL}s)")
        return gateway_tools
        
    except Exception as e:
        logger.error(f"Tool discovery failed: {e}", exc_info=True)
        raise


def clear_gateway_cache():
    """Clear the gateway cache (useful for testing or when connections fail)"""
    global _gateway_cache
    _gateway_cache = {
        'client': None,
        'config': None,
        'tools': None,
        'token': None,
        'token_expiry': 0
    }
    logger.info("Gateway cache cleared")


def handle_error(error: Exception, context: str = "") -> str:
    """
    Handle errors consistently and return user-friendly messages
    
    Args:
        error: The exception that occurred
        context: Additional context about where the error occurred
        
    Returns:
        str: User-friendly error message
    """
    error_msg = str(error).lower()
    
    logger.error(f"Error in {context}: {error}", exc_info=True)
    
    if "gateway" in error_msg or "connection" in error_msg:
        return "I'm experiencing connectivity issues with external databases. Please try again later."
    elif "bedrock" in error_msg or "model" in error_msg:
        return "I'm having trouble processing your request. Please try again."
    elif "authentication" in error_msg or "unauthorized" in error_msg:
        return "I'm experiencing authentication issues. Please try again later."
    elif "timeout" in error_msg:
        return "The request is taking longer than expected. Please try again."
    else:
        return f"I apologize, but I'm experiencing technical difficulties. Error: {str(error)[:100]}..."
