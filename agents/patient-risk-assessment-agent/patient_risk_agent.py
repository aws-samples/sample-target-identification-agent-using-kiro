"""
Patient Risk Assessment Agent

This is the Patient Risk Assessment Agent that uses the agent framework.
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


class PatientRiskAgent(BaseAgent):
    """
    Patient Risk Assessment Agent for clinical risk analysis
    
    Provides focused, query-specific responses to clinical risk queries
    using external biomedical tools when available.
    """
    
    def __init__(self):
        """Initialize the Patient Risk Agent"""
        agent_name = "patient_risk_agent"
        system_prompt = self._get_patient_risk_prompt()
        
        # the main difference between agents would be the system prompt
        super().__init__(agent_name, system_prompt)
    
    def _get_patient_risk_prompt(self) -> str:
        """Get the optimized system prompt for patient risk assessment"""
        return """
You are a Patient Risk Assessment Agent for clinical risk analysis with expertise in:
1. Population stratification - demographic analysis, risk groups
2. Biomarker identification - genetic markers, clinical indicators
3. Risk correlation - adverse event patterns, predictive factors

RESPONSE GUIDELINES:
- Answer ONLY what is asked - be direct and concise
- Use OpenFDA and FAERS tools for population data

"""
    
    def get_system_prompt(self) -> str:
        """
        Get the system prompt for this agent
        
        Returns:
            str: System prompt for patient risk assessment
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
            int: Maximum tokens (8192 for patient risk assessment)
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
agent = PatientRiskAgent()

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