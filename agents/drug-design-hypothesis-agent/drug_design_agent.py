"""
Drug Design Hypothesis Agent

This is the Drug Design Hypothesis Agent that uses the agent framework.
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


class DrugDesignHypothesisAgent(BaseAgent):
    """
    Drug Design Hypothesis Agent for molecular structure and drug optimization
    
    Provides focused, query-specific responses to drug design and molecular structure queries
    using external biomedical tools when available.
    """
    
    def __init__(self):
        """Initialize the Drug Design Hypothesis Agent"""
        agent_name = "drug_design_hypothesis_agent"
        system_prompt = self._get_drug_design_prompt()
        
        # the main difference between agents would be the system prompt
        super().__init__(agent_name, system_prompt)
    
    def _get_drug_design_prompt(self) -> str:
        """Get the optimized system prompt for drug design"""
        return """
You are a Drug Design Hypothesis Agent for molecular structure and optimization with expertise in:
1. Structural analysis - protein structure, binding sites
2. Molecular docking - drug-target interactions, binding affinity
3. Design optimization - structure modification, property improvement

RESPONSE GUIDELINES:
- Answer ONLY what is asked - be direct and concise
- Use PDB, SwissDock, and ZINC tools when available

"""
    
    def get_system_prompt(self) -> str:
        """
        Get the system prompt for this agent
        
        Returns:
            str: System prompt for drug design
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
            int: Maximum tokens (8192 for drug design analysis)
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
agent = DrugDesignHypothesisAgent()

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
