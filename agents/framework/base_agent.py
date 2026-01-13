"""
BaseAgent class for the agent framework

Provides standardized agent initialization, request processing, and error handling
that can be inherited by specific agent implementations.
"""

import os
import logging
import time
import uuid
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional

from strands import Agent
from strands.models import BedrockModel
from bedrock_agentcore.runtime import BedrockAgentCoreApp
from aws_lambda_powertools.metrics import MetricUnit

from utils import (
    setup_observability,
    create_gateway_client,
    get_gateway_tools_with_client,
    handle_error
)

# Configure logging for CloudWatch compatibility
# Use structured format with full exception traces
log_level = os.environ.get('LOG_LEVEL', 'INFO').upper()
logging.basicConfig(
    level=getattr(logging, log_level, logging.INFO),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S',
    force=True  # Override any existing config
)

# Ensure all loggers output to stdout (CloudWatch captures stdout)
root_logger = logging.getLogger()
root_logger.setLevel(getattr(logging, log_level, logging.INFO))

# Set third-party loggers to WARNING to reduce noise
logging.getLogger('urllib3').setLevel(logging.WARNING)
logging.getLogger('botocore').setLevel(logging.WARNING)
logging.getLogger('boto3').setLevel(logging.WARNING)

logger = logging.getLogger(__name__)


class BaseAgent(ABC):
    """
    Base class for all agents providing common functionality
    
    This class handles:
    - Configuration validation and loading
    - Observability setup (logging, metrics, tracing)
    - Database gateway connection with fallback
    - Standardized request processing pipeline
    - Error handling and recovery
    """
    
    def __init__(self, agent_name: str, system_prompt: str):
        """
        Initialize the base agent
        
        Args:
            agent_name: Name of the agent for configuration and observability
            system_prompt: System prompt for the agent
        """
        self.agent_name = agent_name
        self.system_prompt = system_prompt
        self.config = self._load_configuration()
        
        # Perform startup validation and initialization
        try:
            self._initialize()
        except Exception as e:
            logger.error(f"{self.agent_name} initialization failed: {e}")
            raise
    
    def _load_configuration(self) -> Dict[str, Any]:
        """Load configuration from environment variables with defaults"""
        return {
            'bedrock_model_id': os.getenv('BEDROCK_MODEL_ID', 'us.anthropic.claude-haiku-4-5-20251001-v1:0'),
            'aws_region': os.getenv('AWS_REGION', 'us-east-1'),
            'agent_description': os.getenv('AGENT_DESCRIPTION', f'{self.agent_name} agent'),
            'log_level': os.getenv('LOG_LEVEL', 'INFO'),
            'gateway_timeout': int(os.getenv('GATEWAY_TIMEOUT', '30')),
            'max_retries': int(os.getenv('MAX_RETRIES', '3'))
        }
    
    def _initialize(self):
        """Initialize all agent components"""
        
        # Set up observability
        (self.tracer, self.metrics, self.observability_logger, 
         self.agentcore_tracer, self.agentcore_metrics, self.agentcore_logger) = setup_observability(self.agent_name)
        
        # Initialize AgentCore app
        self.app = BedrockAgentCoreApp()
        
        # Initialize Bedrock model with error handling
        try:
            # Allow subclasses to override model_id
            model_id = self.get_model_id() if hasattr(self, 'get_model_id') else self.config.get('bedrock_model_id')
            
            self.model = BedrockModel(
                model_id=model_id,
                region_name=self.config.get('aws_region'),
                max_tokens=self.get_model_max_tokens(),
                temperature=self.get_model_temperature(),
                top_p=None  # Explicitly set to None to avoid conflict with temperature
            )
        except Exception as e:
            logger.error(f"Failed to initialize Bedrock model: {e}")
            raise
    
    @abstractmethod
    def get_system_prompt(self) -> str:
        """
        Get the system prompt for this agent
        
        Returns:
            str: System prompt text
        """
        return self.system_prompt
    
    @abstractmethod
    def get_agent_name(self) -> str:
        """
        Get the name of this agent
        
        Returns:
            str: Agent name
        """
        return self.agent_name
    
    def get_model_max_tokens(self) -> int:
        """
        Get max tokens for the model (can be overridden by subclasses)
        
        Returns:
            int: Maximum tokens
        """
        return 10000
    
    def get_model_temperature(self) -> float:
        """
        Get temperature for the model (can be overridden by subclasses)
        
        Returns:
            float: Model temperature
        """
        return 0.25
    
    async def invoke(self, payload: Dict[str, Any], context: Optional[Any] = None, session_manager=None):
        """
        Process a request through the standardized pipeline
        
        Args:
            payload: Request payload containing the prompt
            context: Optional Lambda context
            session_manager: Optional session manager for conversation persistence
            
        Returns:
            str: Agent response
        """
        # Generate unique request ID for tracing
        request_id = str(uuid.uuid4())
        start_time = time.time()
        
        
        # Add custom metrics
        self.metrics.add_metric(name="AgentInvocation", unit=MetricUnit.Count, value=1)
        
        # Start AgentCore tracing
        with self.agentcore_tracer.trace(f"{self.agent_name}_invocation", request_id=request_id):
            try:
                prompt = payload.get("prompt", "Hello")
                
                # Try to connect to DatabaseGateway with timeout and fallback
                try:
                    with self.agentcore_tracer.trace("database_gateway_connection"):
                        # Create gateway client
                        mcp_client, gateway_config = create_gateway_client()
                        
                        # Use the MCP client within its context manager
                        with mcp_client:
                            gateway_tools = get_gateway_tools_with_client(mcp_client)
                            
                            # Add metric for successful tool discovery
                            self.metrics.add_metric(name="DatabaseGatewayConfigSuccess", unit=MetricUnit.Count, value=1)
                            self.metrics.add_metric(name="ToolsDiscovered", unit=MetricUnit.Count, value=len(gateway_tools))
                            
                            # Create agent with tools
                            with self.agentcore_tracer.trace("agent_creation_with_tools"):
                                # Create agent with session manager if provided
                                agent_kwargs = {
                                    "tools": gateway_tools,
                                    "system_prompt": self.get_system_prompt(),
                                    "model": self.model
                                }
                                if session_manager:
                                    agent_kwargs["session_manager"] = session_manager
                                    
                                agent = Agent(**agent_kwargs)
                            
                            # Process request with full observability
                            with self.agentcore_tracer.trace("agent_processing_with_tools"):
                                logger.info("Processing request with tools...")

                                response = agent.stream_async(prompt)
                                tool_name = None  # Initialize tool_name

                                async for event in response:

                                    if (
                                        "current_tool_use" in event
                                        and event["current_tool_use"].get("name") != tool_name
                                    ):
                                        tool_name = event["current_tool_use"]["name"]
                                        yield f"\n\n🔧 Using tool: {tool_name}\n\n"

                                    if "data" in event:
                                        tool_name = None
                                        yield event["data"]
                                
                                # Log successful processing
                                processing_time = time.time() - start_time
                                self.metrics.add_metric(name="ProcessingTimeWithTools", unit=MetricUnit.Seconds, value=processing_time)
                                self.metrics.add_metric(name="SuccessfulProcessingWithTools", unit=MetricUnit.Count, value=1)
                                
                                self.observability_logger.info(
                                    "Request processed successfully with tools",
                                    extra={
                                        "request_id": request_id,
                                        "processing_time": processing_time,
                                        "tools_used": len(gateway_tools),
                                        "response_length": len(str(response))
                                    }
                                )
                                
                                logger.info("✅ Request processed successfully with tools")
                            
                            
                except Exception as gateway_error:
                    # Log gateway failure with observability
                    self.metrics.add_metric(name="DatabaseGatewayFailure", unit=MetricUnit.Count, value=1)
                    self.agentcore_logger.error(
                        "DatabaseGateway connection failed",
                        extra={
                            "request_id": request_id,
                            "error": str(gateway_error),
                            "fallback_mode": True
                        }
                    )
                    
                    logger.warning(f"DatabaseGateway connection failed: {gateway_error}")
                    logger.info("Falling back to agent without tools...")
                    
                    # Fallback: Create agent without tools with tracing
                    with self.agentcore_tracer.trace("agent_fallback_mode"):
                        fallback_prompt = self.get_system_prompt() + "\n\nNote: External tools are currently unavailable. Please provide responses based on your training data."
                        
                        # Create agent with session manager if provided
                        agent_kwargs = {
                            "tools": [],  # No tools
                            "system_prompt": fallback_prompt,
                            "model": self.model
                        }
                        if session_manager:
                            agent_kwargs["session_manager"] = session_manager
                                    
                        agent = Agent(**agent_kwargs)
                        
                        logger.info("Processing request without tools...")
                        response = agent.stream_async(prompt)
                        tool_name = None  # Initialize tool_name

                        async for event in response:

                            if (
                                "current_tool_use" in event
                                and event["current_tool_use"].get("name") != tool_name
                            ):
                                tool_name = event["current_tool_use"]["name"]
                                yield f"\n\n🔧 Using tool: {tool_name}\n\n"

                            if "data" in event:
                                tool_name = None
                                yield event["data"]

                        
                        # Log fallback processing
                        processing_time = time.time() - start_time
                        self.metrics.add_metric(name="ProcessingTimeWithoutTools", unit=MetricUnit.Seconds, value=processing_time)
                        self.metrics.add_metric(name="FallbackProcessing", unit=MetricUnit.Count, value=1)
                        
                        self.observability_logger.info(
                            "Request processed in fallback mode",
                            extra={
                                "request_id": request_id,
                                "processing_time": processing_time,
                                "fallback_mode": True,
                                "response_length": len(str(response))
                            }
                        )
                        
                        logger.info("✅ Request processed successfully without tools")
                
            except Exception as e:
                # Log complete failure with full observability
                processing_time = time.time() - start_time
                self.metrics.add_metric(name="AgentInvocationFailure", unit=MetricUnit.Count, value=1)
                self.metrics.add_metric(name="FailedProcessingTime", unit=MetricUnit.Seconds, value=processing_time)
                
                self.agentcore_logger.error(
                    "Agent invocation failed completely",
                    extra={
                        "request_id": request_id,
                        "error": str(e),
                        "processing_time": processing_time,
                        "failure_type": "complete_failure"
                    }
                )
                
                logger.error(f"Agent invocation failed completely: {e}")
                logger.exception("Full exception details:")
