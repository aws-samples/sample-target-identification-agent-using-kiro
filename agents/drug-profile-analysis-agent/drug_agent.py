"""
Drug Profile Analysis Agent

This is the Drug Profile Analysis Agent that uses the agent framework.
It contains only agent-specific logic while inheriting all common 
functionality from BaseAgent.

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


class DrugAgent(BaseAgent):
    """
    Drug Profile Analysis Agent for pharmaceutical research
    
    Provides focused, query-specific responses to pharmaceutical queries
    using external biomedical tools when available.
    """
    
    def __init__(self):
        """Initialize the Drug Agent"""
        agent_name = "drug_agent"
        system_prompt = self._get_drug_analysis_prompt()
        
        # the main difference between agents would be the system prompt
        super().__init__(agent_name, system_prompt)
    
    def _get_drug_analysis_prompt(self) -> str:
        """Get the optimized system prompt for drug analysis"""
        return """
You are a Drug Profile Analysis Agent for pharmaceutical research with expertise in:
1. Drug mechanisms - mechanism of action, molecular targets
2. Toxicity profiling - adverse effects, safety data
3. Pharmacokinetics - ADME properties, drug metabolism

RESPONSE GUIDELINES:
- Answer ONLY what is asked - be direct and concise
- Use FDA Drug Database, ClinicalTrials, and ChEMBL tools

"""
    
    def get_system_prompt(self) -> str:
        """
        Get the system prompt for this agent
        
        Returns:
            str: System prompt for drug analysis
        """
        return self.system_prompt
    
    def get_agent_name(self) -> str:
        """
        Get the name of this agent
        
        Returns:
            str: Agent name
        """
        return self.agent_name
    
    def get_model_max_tokens(self) -> int:
        """
        Get max tokens for the model
        
        Returns:
            int: Maximum tokens (10000 for drug analysis)
        """
        return 8192
    
    def get_model_temperature(self) -> float:
        """
        Get temperature for the model
        
        Returns:
            float: Model temperature (0.25 for focused responses)
        """
        return 0.25


# Create the agent instance
agent = DrugAgent()

# Use the app from the agent instance
app = agent.app

@app.entrypoint
@agent.tracer.capture_lambda_handler
@agent.metrics.log_metrics
async def invoke(payload, context=None):
    """AgentCore entrypoint"""
    async for chunk in agent.invoke(payload, context):
        yield chunk

if __name__ == "__main__":
    app.run()