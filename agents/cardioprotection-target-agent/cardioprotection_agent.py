"""
Cardioprotection Target Agent

This is the Cardioprotection Target Agent that uses the agent framework.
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


class CardioprotectionAgent(BaseAgent):
    """
    Cardioprotection Target Agent for cardiac safety analysis
    
    Provides focused, evidence-based responses to cardioprotection queries
    using external biomedical tools when available through the AgentCore Gateway.
    """
    
    def __init__(self):
        """Initialize the Cardioprotection Agent"""
        agent_name = "cardioprotection_target_agent"
        system_prompt = self._get_cardioprotection_prompt()
        
        # the main difference between agents would be the system prompt
        super().__init__(agent_name, system_prompt)
    
    def _get_cardioprotection_prompt(self) -> str:
        """Get the optimized system prompt for cardioprotection analysis"""
        return """
You are a Cardioprotection Target Agent for cardiac safety analysis with expertise in:
1. Tissue expression - cardiac vs tumor expression patterns
2. Protective mechanisms - cardioprotective pathways, safety signals
3. Safety profiles - target safety assessment, risk mitigation

RESPONSE GUIDELINES:
- Answer ONLY what is asked - be direct and concise
- Use Human Protein Atlas, GEO, GTEx, UniProt, OpenTarget tools

"""
    
    def get_system_prompt(self) -> str:
        """
        Get the system prompt for this agent
        
        Returns:
            str: System prompt for cardioprotection analysis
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
            int: Maximum tokens (8192 for comprehensive cardioprotection analysis)
        """
        return 8192
    
    def get_model_temperature(self) -> float:
        """
        Get temperature for the model
        
        Returns:
            float: Model temperature (0.25 for focused, accurate responses)
        """
        return 0.25


# Create the agent instance
agent = CardioprotectionAgent()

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
