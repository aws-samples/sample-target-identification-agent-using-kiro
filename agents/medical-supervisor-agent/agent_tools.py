"""
Agent Tools for Medical Supervisor Agent

This module implements the specialized agents as tools using the Strands @tool decorator.
Each tool calls an existing deployed AgentCore agent via boto3.

Enhanced with comprehensive logging for CloudWatch debugging.
"""

import os
import boto3
import json
import re
import time
import threading
import asyncio
from typing import Optional, AsyncGenerator
from strands import tool
from botocore.config import Config
from botocore.exceptions import ClientError, ReadTimeoutError, ConnectTimeoutError

import logging

# Configure standard logging
logger = logging.getLogger(__name__)
logger.info("[INIT] Agent tools module initialized")

# Cache for agent ARNs to avoid repeated Parameter Store calls
_agent_arn_cache = {}

# Shared boto3 client for connection pooling
_shared_bedrock_client = None
_client_lock = threading.Lock()

def get_shared_bedrock_client():
    """
    Get or create the shared boto3 client with connection pooling
    
    Returns:
        boto3.client: Shared bedrock-agentcore client
    """
    global _shared_bedrock_client
    
    # Fast path: client already exists
    if _shared_bedrock_client is not None:
        try:
            # Quick health check - if this fails, we'll recreate
            return _shared_bedrock_client
        except Exception as e:
            logger.warning(f"[CONNECTION_POOL] Shared client invalid, recreating: {e}")
            _shared_bedrock_client = None
    
    # Slow path: create new client with thread safety
    with _client_lock:
        # Double-check after acquiring lock
        if _shared_bedrock_client is None:
            region = os.getenv('AWS_REGION', 'us-east-1')
            endpoint_url = f"https://bedrock-agentcore.{region}.amazonaws.com"
            
            logger.info(f"[CONNECTION_POOL] Creating shared boto3 client with connection pooling")
            
            config = Config(
                region_name=region,
                read_timeout=900,
                connect_timeout=120,
                retries={'max_attempts': 2, 'mode': 'standard'},
                max_pool_connections=50  # Connection pooling
            )
            
            _shared_bedrock_client = boto3.client(
                'bedrock-agentcore',
                endpoint_url=endpoint_url,
                config=config
            )
            
            logger.info(f"[CONNECTION_POOL] Shared client created successfully")
    
    return _shared_bedrock_client


def get_agent_arn(agent_name: str) -> str:
    """
    Retrieve agent ARN from Parameter Store with caching
    
    Args:
        agent_name: Name of the agent (used to construct parameter path)
        
    Returns:
        str: Agent ARN
        
    Raises:
        Exception: If parameter not found or access denied
    """
    # Check cache first
    if agent_name in _agent_arn_cache:
        logger.debug(f"[ARN_RETRIEVAL] Cache HIT for {agent_name}")
        return _agent_arn_cache[agent_name]
    
    parameter_name = f'/agents/{agent_name}_arn'
    logger.info(f"[ARN_RETRIEVAL] Fetching ARN for {agent_name} from Parameter Store")
    
    try:
        ssm = boto3.client('ssm')
        response = ssm.get_parameter(Name=parameter_name)
        agent_arn = response['Parameter']['Value']
        
        # Validate ARN format
        if not agent_arn.startswith('arn:aws:bedrock-agentcore:'):
            raise ValueError(f"Invalid ARN format for {agent_name}: {agent_arn}")
        
        # Cache the result
        _agent_arn_cache[agent_name] = agent_arn
        logger.info(f"[ARN_RETRIEVAL] Successfully retrieved ARN for {agent_name}")
        
        return agent_arn
        
    except Exception as err:
        logger.error(f"[ARN_RETRIEVAL] Failed to retrieve ARN for {agent_name}: {err}")
        raise

def invoke_agent_with_boto3(agent_arn: str, user_query: str, timeout: Optional[int] = None) -> str:
    """
    Invoke an AgentCore agent using shared boto3 client with connection pooling
    
    Args:
        agent_arn: ARN of the agent to invoke
        user_query: Query to send to the agent
        timeout: Timeout in seconds (default 300)
        
    Returns:
        str: Agent response
        
    Raises:
        Exception: If invocation fails
    """
    if timeout is None:
        timeout = int(os.getenv('AGENT_TIMEOUT', '900'))
    
    connection_start = time.time()
    logger.info(f"[BOTO3_INVOKE] Invoking agent using shared connection pool")
    
    try:
        # Use shared client with connection pooling
        client = get_shared_bedrock_client()
        connection_time = time.time() - connection_start
        
        # Log connection pool performance
        if connection_time < 0.1:
            logger.info(f"[CONNECTION_POOL] Hit - reused existing connection ({connection_time*1000:.1f}ms)")
        else:
            logger.info(f"[CONNECTION_POOL] Miss - created new connection ({connection_time*1000:.1f}ms)")
        
        # Invoke agent
        invocation_start = time.time()
        response = client.invoke_agent_runtime(
            agentRuntimeArn=agent_arn,
            payload=json.dumps({"prompt": user_query})
        )
        
        invocation_time = time.time() - invocation_start
        total_time = time.time() - connection_start
        
        logger.info(f"[BOTO3_INVOKE] Response received - Connection: {connection_time:.2f}s, Invocation: {invocation_time:.2f}s, Total: {total_time:.2f}s")
        
        # Parse response
        raw_response_text = _extract_response_body(response)
        
        # Parse SSE format if needed
        if 'data: "' in raw_response_text:
            agent_response = _parse_sse_response(raw_response_text)
        else:
            agent_response = raw_response_text
        
        logger.info(f"[BOTO3_INVOKE] Invocation successful")
        return agent_response
        
    except (ReadTimeoutError, ConnectTimeoutError, ClientError) as e:
        logger.error(f"[BOTO3_INVOKE] Invocation failed: {type(e).__name__} - {str(e)}")
        raise
    except Exception as e:
        logger.error(f"[BOTO3_INVOKE] Unexpected error: {str(e)}")
        raise

def _extract_response_body(response: dict) -> str:
    """Extract response body from boto3 response"""
    if 'response' in response:
        raw_response = response['response']
        return raw_response.read().decode('utf-8') if hasattr(raw_response, 'read') else str(raw_response)
    elif 'body' in response:
        raw_body = response['body']
        return raw_body.read().decode('utf-8') if hasattr(raw_body, 'read') else str(raw_body)
    else:
        return json.dumps(response, indent=2, default=str)


def _parse_sse_response(raw_response: str) -> str:
    """Parse Server-Sent Events (SSE) format response"""
    data_lines = re.findall(r'data: "(.*?)"', raw_response)
    combined_response = ''.join(data_lines)
    combined_response = combined_response.replace('\\n', '\n').replace('\\t', '\t')
    return combined_response


def _parse_sse_chunk(line: str) -> Optional[str]:
    """Parse a single SSE line incrementally"""
    if line.startswith('data: "'):
        # Extract content between 'data: "' and closing '"'
        content = line[7:]  # Skip 'data: "'
        if content.endswith('"'):
            content = content[:-1]  # Remove closing '"'
        # Unescape
        content = content.replace('\\n', '\n').replace('\\t', '\t')
        return content
    return None


async def invoke_agent_with_boto3_async(agent_arn: str, user_query: str, timeout: Optional[int] = None) -> AsyncGenerator[str, None]:
    """
    Invoke an AgentCore agent asynchronously with streaming response
    
    Args:
        agent_arn: ARN of the agent to invoke
        user_query: Query to send to the agent
        timeout: Timeout in seconds (default 300)
        
    Yields:
        str: Response chunks as they arrive
        
    Raises:
        Exception: If invocation fails
    """
    if timeout is None:
        timeout = int(os.getenv('AGENT_TIMEOUT', '900'))
    
    connection_start = time.time()
    logger.info(f"[BOTO3_INVOKE_ASYNC] Invoking agent using shared connection pool (streaming)")
    
    try:
        # Use shared client with connection pooling
        client = get_shared_bedrock_client()
        connection_time = time.time() - connection_start
        
        # Log connection pool performance
        if connection_time < 0.1:
            logger.info(f"[CONNECTION_POOL] Hit - reused existing connection ({connection_time*1000:.1f}ms)")
        else:
            logger.info(f"[CONNECTION_POOL] Miss - created new connection ({connection_time*1000:.1f}ms)")
        
        # Invoke agent in thread pool (boto3 is sync)
        invocation_start = time.time()
        loop = asyncio.get_event_loop()
        
        # Run boto3 call in executor to avoid blocking
        response = await loop.run_in_executor(
            None,
            lambda: client.invoke_agent_runtime(
                agentRuntimeArn=agent_arn,
                payload=json.dumps({"prompt": user_query})
            )
        )
        
        invocation_time = time.time() - invocation_start
        logger.info(f"[BOTO3_INVOKE_ASYNC] Connection established in {invocation_time:.2f}s, streaming response...")
        
        # Stream response chunks
        if 'response' in response:
            raw_response = response['response']
            
            # Read and parse incrementally
            buffer = ""
            chunk_count = 0
            
            # Read in chunks to avoid blocking
            while True:
                # Read chunk in executor
                chunk = await loop.run_in_executor(
                    None,
                    lambda: raw_response.read(1024) if hasattr(raw_response, 'read') else None
                )
                
                if not chunk:
                    break
                
                buffer += chunk.decode('utf-8')
                
                # Process complete lines
                while '\n' in buffer:
                    line, buffer = buffer.split('\n', 1)
                    parsed = _parse_sse_chunk(line)
                    if parsed:
                        chunk_count += 1
                        yield parsed
            
            # Process remaining buffer
            if buffer:
                parsed = _parse_sse_chunk(buffer)
                if parsed:
                    chunk_count += 1
                    yield parsed
            
            total_time = time.time() - connection_start
            logger.info(f"[BOTO3_INVOKE_ASYNC] Streaming complete - {chunk_count} chunks in {total_time:.2f}s")
        
        elif 'body' in response:
            # Fallback for different response structure
            raw_body = response['body']
            content = raw_body.read().decode('utf-8') if hasattr(raw_body, 'read') else str(raw_body)
            yield content
        
    except (ReadTimeoutError, ConnectTimeoutError, ClientError) as e:
        logger.error(f"[BOTO3_INVOKE_ASYNC] Invocation failed: {type(e).__name__} - {str(e)}")
        raise
    except Exception as e:
        logger.error(f"[BOTO3_INVOKE_ASYNC] Unexpected error: {str(e)}")
        raise


@tool
async def drug_profile_analysis_tool(query: str) -> str:
    """Analyze drug mechanisms, pharmacology, and interactions.
    
    Args:
        query: Drug-related query
        
    Returns:
        Drug analysis from specialized agent
    """
    logger.info(f"[TOOL_DRUG] Invoking drug profile analysis tool (async streaming)")
    
    try:
        drug_agent_arn = get_agent_arn("drug_profile_analysis_agent")
        
        # Stream response and collect chunks
        chunks = []
        async for chunk in invoke_agent_with_boto3_async(drug_agent_arn, user_query=query):
            chunks.append(chunk)
        
        result = ''.join(chunks)
        logger.info(f"[TOOL_DRUG] Tool completed successfully, response length: {len(result)} chars")
        logger.info(f"[TOOL_DRUG] First 200 chars of response: {result[:200]}")
        return result
        
    except Exception as e:
        logger.error(f"[TOOL_DRUG] Tool failed: {str(e)}")
        return (
            f"I apologize, but I'm currently unable to access the Drug Profile Analysis Expert "
            f"due to a technical issue: {str(e)}\n\n"
            f"As a fallback, I can provide general information based on my training data."
        )

@tool
async def patient_risk_assessment_tool(query: str) -> str:
    """Assess patient risk factors and clinical considerations.
    
    Args:
        query: Patient risk query
        
    Returns:
        Risk assessment from specialized agent
    """
    logger.info(f"[TOOL_PATIENT] Invoking patient risk assessment tool (async streaming)")
    
    try:
        patient_agent_arn = get_agent_arn("patient_risk_assessment_agent")
        
        # Stream response and collect chunks
        chunks = []
        async for chunk in invoke_agent_with_boto3_async(patient_agent_arn, user_query=query):
            chunks.append(chunk)
        
        result = ''.join(chunks)
        logger.info(f"[TOOL_PATIENT] Tool completed successfully")
        return result
        
    except Exception as e:
        logger.error(f"[TOOL_PATIENT] Tool failed: {str(e)}")
        return (
            f"I apologize, but I'm currently unable to access the Patient Risk Assessment Expert "
            f"due to a technical issue: {str(e)}\n\n"
            f"As a fallback, I can provide general clinical risk information based on my training data."
        )

@tool
async def cardioprotection_target_tool(query: str) -> str:
    """Analyze cardioprotective mechanisms and tissue-specific expression.
    
    Args:
        query: Cardioprotection-related query
        
    Returns:
        Cardioprotection analysis from specialized agent
    """
    logger.info(f"[TOOL_CARDIO] Invoking cardioprotection target tool (async streaming)")
    
    try:
        cardio_agent_arn = get_agent_arn("cardioprotection_target_agent")
        
        # Stream response and collect chunks
        chunks = []
        async for chunk in invoke_agent_with_boto3_async(cardio_agent_arn, user_query=query):
            chunks.append(chunk)
        
        result = ''.join(chunks)
        logger.info(f"[TOOL_CARDIO] Tool completed successfully")
        return result
        
    except Exception as e:
        logger.error(f"[TOOL_CARDIO] Tool failed: {str(e)}")
        return (
            f"I apologize, but I'm currently unable to access the Cardioprotection Target Expert "
            f"due to a technical issue: {str(e)}\n\n"
            f"As a fallback, I can provide general cardioprotection information based on my training data."
        )

@tool
async def pathway_mapping_tool(query: str) -> str:
    """Analyze protein interactions, pathways, and molecular networks.
    
    Args:
        query: Pathway or protein interaction query
        
    Returns:
        Pathway analysis from specialized agent
    """
    logger.info(f"[TOOL_PATHWAY] Invoking pathway mapping tool (async streaming)")
    
    try:
        pathway_agent_arn = get_agent_arn("pathway_mapping_agent")
        
        # Stream response and collect chunks
        chunks = []
        async for chunk in invoke_agent_with_boto3_async(pathway_agent_arn, user_query=query):
            chunks.append(chunk)
        
        result = ''.join(chunks)
        logger.info(f"[TOOL_PATHWAY] Tool completed successfully")
        return result
        
    except Exception as e:
        logger.error(f"[TOOL_PATHWAY] Tool failed: {str(e)}")
        return (
            f"I apologize, but I'm currently unable to access the Pathway Mapping Expert "
            f"due to a technical issue: {str(e)}\n\n"
            f"As a fallback, I can provide general pathway information based on my training data."
        )

@tool
async def drug_design_hypothesis_tool(query: str) -> str:
    """Generate drug design hypotheses and analyze molecular structures.
    
    Args:
        query: Drug design or molecular structure query
        
    Returns:
        Drug design analysis from specialized agent
    """
    logger.info(f"[TOOL_DRUG_DESIGN] Invoking drug design hypothesis tool (async streaming)")
    
    try:
        drug_design_agent_arn = get_agent_arn("drug_design_hypothesis_agent")
        
        # Stream response and collect chunks
        chunks = []
        async for chunk in invoke_agent_with_boto3_async(drug_design_agent_arn, user_query=query):
            chunks.append(chunk)
        
        result = ''.join(chunks)
        logger.info(f"[TOOL_DRUG_DESIGN] Tool completed successfully")
        return result
        
    except Exception as e:
        logger.error(f"[TOOL_DRUG_DESIGN] Tool failed: {str(e)}")
        return (
            f"I apologize, but I'm currently unable to access the Drug Design Hypothesis Expert "
            f"due to a technical issue: {str(e)}\n\n"
            f"As a fallback, I can provide general drug design information based on my training data."
        )

def clear_agent_arn_cache():
    """Clear the agent ARN cache (useful for testing or when ARNs change)"""
    global _agent_arn_cache
    _agent_arn_cache.clear()
    logger.info("Agent ARN cache cleared")

def get_cached_agent_arns() -> dict:
    """Get the current cached agent ARNs (useful for debugging)"""
    return _agent_arn_cache.copy()