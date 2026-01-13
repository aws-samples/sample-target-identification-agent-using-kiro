"""
Molecular Pathway Mapping Agent

This is the Molecular Pathway Mapping Agent that uses the agent framework.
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


class PathwayMappingAgent(BaseAgent):
    """
    Molecular Pathway Mapping Agent for protein interaction and pathway analysis
    
    Provides focused, query-specific responses to pathway and protein interaction queries
    using external biomedical tools when available.
    """
    
    def __init__(self):
        """Initialize the Pathway Mapping Agent"""
        agent_name = "pathway_mapping_agent"
        system_prompt = self._get_pathway_analysis_prompt()
        
        # the main difference between agents would be the system prompt
        super().__init__(agent_name, system_prompt)
    
    def _get_pathway_analysis_prompt(self) -> str:
        """Get the optimized system prompt for pathway analysis"""
        return """
You are a Molecular Pathway Mapping Agent for protein interaction and pathway analysis with expertise in:
1. Protein interactions - protein-protein networks
2. Signaling pathways - cellular signaling cascades
3. Network analysis - pathway connectivity, regulation

RESPONSE GUIDELINES:
- Answer ONLY what is asked - be direct and concise
- Use STRING, Reactome, and KEGG tools

"""
    
    def get_system_prompt(self) -> str:
        """
        Get the system prompt for this agent
        
        Returns:
            str: System prompt for pathway analysis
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
            int: Maximum tokens (8192 for pathway analysis)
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
agent = PathwayMappingAgent()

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
