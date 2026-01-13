"""
Medical Supervisor Agent

This is the Medical Supervisor Agent that uses the agent framework and implements
the "Agents as Tools" pattern. It coordinates specialized medical agents to provide
comprehensive responses to medical and pharmaceutical queries.

TO DEPLOY, all that is needed is to run python deploy.py
"""

# Import the base agent and AgentCore app
import sys
import os

# Add framework to Python path - try multiple locations
possible_paths = [
    os.path.join(os.path.dirname(__file__), 'framework'),  # Same directory (deployment)
    os.path.join(os.path.dirname(os.path.dirname(__file__)), 'framework'),  # Parent directory (local dev)
]

for path in possible_paths:
    if os.path.exists(path):
        sys.path.insert(0, path)
        break

from base_agent import BaseAgent
from bedrock_agentcore.runtime import BedrockAgentCoreApp

# Import the agent tools
from agent_tools import drug_profile_analysis_tool, patient_risk_assessment_tool, cardioprotection_target_tool, pathway_mapping_tool, drug_design_hypothesis_tool

from strands import Agent
from strands.models import BedrockModel

import logging
import uuid
import time
import traceback
from aws_lambda_powertools.metrics import MetricUnit

# Configure standard logging
supervisor_logger = logging.getLogger("medical_supervisor_agent")
supervisor_logger.info("[SUPERVISOR_INIT] Supervisor agent initialized")


class MedicalSupervisorAgent(BaseAgent):
    """
    Medical Supervisor Agent that coordinates specialized medical experts
    
    Implements the "Agents as Tools" pattern to route queries to appropriate
    specialized agents and synthesize comprehensive responses.
    """
    
    def __init__(self):
        """Initialize the Medical Supervisor Agent"""
        agent_name = "medical_supervisor_agent"
        system_prompt = self._get_supervisor_prompt()
        
        # Initialize the base agent
        super().__init__(agent_name, system_prompt)
        
        # Override the agent creation to include our tools
        self._create_strands_agent()
    
    def _create_strands_agent(self):
        """Create the Strands agent with specialized agent tools"""
        try:
            supervisor_logger.info("[SUPERVISOR_INIT] Creating Strands agent with specialized tools")
            
            # Create the Strands agent with our tools
            self.strands_agent = Agent(
                model=self.model,
                system_prompt=self.get_system_prompt(),
                tools=[drug_profile_analysis_tool, patient_risk_assessment_tool, cardioprotection_target_tool, pathway_mapping_tool, drug_design_hypothesis_tool]
            )
            
            supervisor_logger.info("[SUPERVISOR_INIT] Strands agent created successfully")
            self.observability_logger.info("Strands agent created with specialized tools")
            
        except Exception as e:
            supervisor_logger.error(f"[SUPERVISOR_INIT] Failed to create Strands agent: {str(e)}")
            self.observability_logger.error(f"Failed to create Strands agent: {str(e)}")
            raise
    
    def _get_supervisor_prompt(self) -> str:
        """Get the optimized system prompt for medical supervision and routing"""
        return """You are a medical supervisor coordinating specialized expert agents with expertise in:
1. Query routing - identify appropriate expert agent
2. Response synthesis - integrate expert findings
3. Quality control - remove redundancy, maintain accuracy

AVAILABLE EXPERTS:
- drug_profile_analysis_tool: Drug mechanisms, toxicity, pharmacology
- patient_risk_assessment_tool: Patient populations, risk factors, biomarkers
- cardioprotection_target_tool: Cardioprotection mechanisms, safer targets
- pathway_mapping_tool: Protein interactions, pathways, molecular networks
- drug_design_hypothesis_tool: Drug design, molecular structures, optimization

RESPONSE GUIDELINES:
- Route to appropriate expert agent
- Synthesize response: remove redundancy, keep technical details
- Be direct and efficient

"""
    
    def get_system_prompt(self) -> str:
        """
        Get the system prompt for this agent
        
        Returns:
            str: System prompt for medical supervision
        """
        return self.system_prompt
    
    def get_agent_name(self) -> str:
        """
        Get the name of this agent
        
        Returns:
            str: Agent name
        """
        return self.agent_name
    
    def get_model_id(self) -> str:
        """
        Override model ID for supervisor - use Sonnet 3.7 for better instruction following
        
        Returns:
            str: Model ID
        """
        return "us.anthropic.claude-3-7-sonnet-20250219-v1:0"
    
    def get_model_max_tokens(self) -> int:
        """
        Get max tokens for the model
        
        Returns:
            int: Maximum tokens (8192 for supervisor coordination)
        """
        return 8192
    
    def get_model_temperature(self) -> float:
        """
        Get temperature for the model
        
        Returns:
            float: Model temperature (0.1 for fast, deterministic routing)
        """
        return 0.1
    
    async def invoke(self, payload, context=None):
        """
        Process a request through the supervisor agent with tool coordination
        
        Args:
            payload: Request payload containing the prompt
            context: Optional Lambda context
            
        Yields:
            str: Streaming agent response with tool coordination
        """
        # Generate unique request ID for tracing
        request_id = str(uuid.uuid4())
        start_time = time.time()
        
        # Add custom metrics
        self.metrics.add_metric(name="SupervisorAgentInvocation", unit=MetricUnit.Count, value=1)
        
        # Start AgentCore tracing
        with self.agentcore_tracer.trace(f"{self.agent_name}_invocation", request_id=request_id):
            try:
                prompt = payload.get("prompt", "Hello")
                
                # Log invocation start
                supervisor_logger.info(f"[SUPERVISOR_INVOKE] Processing request: {prompt[:50]}...")
                self.observability_logger.info(f"Processing request (ID: {request_id})")
                
                # Use the Strands agent with tools for processing
                with self.agentcore_tracer.trace("supervisor_agent_processing_with_tools"):
                    supervisor_logger.info("[SUPERVISOR_INVOKE] Calling Strands agent with tools")
                    
                    try:
                        # Stream events from Strands agent with synthesis
                        response = self.strands_agent.stream_async(prompt)
                        event_count = 0
                        
                        supervisor_logger.info("[SUPERVISOR_INVOKE] Processing Strands events with synthesis")
                        
                        tools_used = []
                        synthesized_chunks = []
                        tool_indicator_shown = False
                        
                        async for event in response:
                            event_count += 1
                            supervisor_logger.info(f"[SUPERVISOR_INVOKE] Event #{event_count}: {list(event.keys())}")
                            
                            # DEBUG: Log full event structure to identify duplication
                            if "data" in event:
                                supervisor_logger.info(f"[SUPERVISOR_INVOKE] Event has 'data': {event['data'][:100] if len(event['data']) > 100 else event['data']}")
                            if "content" in event:
                                supervisor_logger.info(f"[SUPERVISOR_INVOKE] Event has 'content': {str(event['content'])[:100]}")
                            
                            # Track tool usage for metrics
                            if "message" in event:
                                message = event["message"]
                                if isinstance(message, dict) and "content" in message:
                                    content = message["content"]
                                    
                                    if isinstance(content, list):
                                        for item in content:
                                            # Check for toolUse (tool being called)
                                            if isinstance(item, dict) and "toolUse" in item:
                                                tool_name = item["toolUse"].get("name", "")
                                                if tool_name and tool_name not in tools_used:
                                                    tools_used.append(tool_name)
                                                    
                                                    # Show expert indicator once
                                                    if not tool_indicator_shown:
                                                        expert_name = {
                                                            "drug_profile_analysis_tool": "Drug Profile Expert",
                                                            "patient_risk_assessment_tool": "Patient Risk Expert",
                                                            "cardioprotection_target_tool": "Cardioprotection Expert",
                                                            "pathway_mapping_tool": "Pathway Mapping Expert",
                                                            "drug_design_hypothesis_tool": "Drug Design Expert"
                                                        }.get(tool_name, tool_name)
                                                        yield f"\n🔬 Consulting {expert_name}...\n\n"
                                                        tool_indicator_shown = True
                                                    
                                                    supervisor_logger.info(f"[SUPERVISOR_INVOKE] Tool called: {tool_name}")
                                            
                                            # Don't extract tool results - let Strands synthesize them
                                            elif isinstance(item, dict) and "toolResult" in item:
                                                supervisor_logger.info("[SUPERVISOR_INVOKE] Tool result received, waiting for synthesis")
                                            
                                            # Capture synthesized text output from supervisor (don't yield yet)
                                            elif isinstance(item, dict) and "text" in item:
                                                text_chunk = item["text"]
                                                supervisor_logger.info(f"[SUPERVISOR_INVOKE] Found text in message.content: {len(text_chunk)} chars")
                                                # Don't yield here - will be in 'data' or 'content' at top level
                            
                            # Stream synthesized content from top-level event keys (PRIORITY ORDER)
                            # Only yield from ONE source to avoid duplication
                            yielded_this_event = False
                            
                            if "data" in event and not yielded_this_event:
                                chunk = event["data"]
                                if chunk:  # Only yield non-empty chunks
                                    supervisor_logger.info(f"[SUPERVISOR_INVOKE] Yielding from 'data': {len(chunk)} chars")
                                    synthesized_chunks.append(chunk)
                                    yield chunk
                                    yielded_this_event = True
                            
                            if "content" in event and isinstance(event["content"], str) and not yielded_this_event:
                                chunk = event["content"]
                                if chunk:  # Only yield non-empty chunks
                                    supervisor_logger.info(f"[SUPERVISOR_INVOKE] Yielding from 'content': {len(chunk)} chars")
                                    synthesized_chunks.append(chunk)
                                    yield chunk
                                    yielded_this_event = True
                        
                        supervisor_logger.info(f"[SUPERVISOR_INVOKE] Processed {event_count} events, synthesized {len(synthesized_chunks)} chunks")
                        
                        # If no synthesized output was streamed, check if we collected any
                        if not synthesized_chunks:
                            supervisor_logger.warning("[SUPERVISOR_INVOKE] No synthesized response collected")
                            yield "\n\n⚠️ No response received.\n\n"
                        
                        supervisor_logger.info(f"[SUPERVISOR_INVOKE] Finished processing")
                        
                        # Log successful processing with metrics
                        processing_time = time.time() - start_time
                        self.metrics.add_metric(name="SupervisorProcessingTime", unit=MetricUnit.Seconds, value=processing_time)
                        self.metrics.add_metric(name="SuccessfulSupervisorProcessing", unit=MetricUnit.Count, value=1)
                        self.metrics.add_metric(name="ToolsUsedCount", unit=MetricUnit.Count, value=len(tools_used))
                        self.metrics.add_metric(name="SynthesisEnabled", unit=MetricUnit.Count, value=1)
                        
                        # Track synthesis usage
                        if len(tools_used) == 1:
                            self.metrics.add_metric(name="SingleToolWithSynthesis", unit=MetricUnit.Count, value=1)
                        
                        supervisor_logger.info(f"[SUPERVISOR_INVOKE] Request processed with synthesis in {processing_time:.2f}s, tools used: {len(tools_used)}")
                        self.observability_logger.info(f"Request processed successfully with synthesis (ID: {request_id})")
                    
                    except Exception as e:
                        # Log failure with full traceback
                        processing_time = time.time() - start_time
                        self.metrics.add_metric(name="SupervisorInvocationFailure", unit=MetricUnit.Count, value=1)
                        
                        error_traceback = traceback.format_exc()
                        supervisor_logger.error(f"[SUPERVISOR_INVOKE] Invocation failed: {str(e)}")
                        supervisor_logger.error(f"[SUPERVISOR_INVOKE] Full traceback:\n{error_traceback}")
                        self.observability_logger.error(f"Supervisor invocation failed (ID: {request_id}): {str(e)}")
                        
                        # Provide graceful error response with more details
                        yield f"\n\n❌ I apologize, but I encountered an error: {str(e)}\n\n"
                        yield f"Error type: {type(e).__name__}\n\n"
                        yield "Please try again, and if the issue persists, the individual specialized agents may still be available directly.\n\n"
            
            except Exception as outer_error:
                # Catch any errors from the outer try block
                supervisor_logger.error(f"[SUPERVISOR_INVOKE] Outer error: {str(outer_error)}", exc_info=True)
                yield f"\n\n❌ Critical error: {str(outer_error)}\n\n"


# Create the agent instance
agent = MedicalSupervisorAgent()

# Use the app from the agent instance
app = agent.app


@app.entrypoint
@agent.tracer.capture_lambda_handler
@agent.metrics.log_metrics
async def invoke(payload, context=None):
    """AgentCore entrypoint"""
    supervisor_logger.info("[ENTRYPOINT] Starting to yield chunks to AgentCore")
    chunk_count = 0
    async for chunk in agent.invoke(payload, context):
        chunk_count += 1
        supervisor_logger.info(f"[ENTRYPOINT] Yielding chunk #{chunk_count}: {len(chunk)} chars")
        yield chunk
    supervisor_logger.info(f"[ENTRYPOINT] Finished yielding {chunk_count} total chunks")


if __name__ == "__main__":
    app.run()
