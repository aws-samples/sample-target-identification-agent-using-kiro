"""
Unified Research Agent

This is the Unified Research Agent that consolidates capabilities of five specialized agents:
- Drug Profile Analysis Agent
- Patient Risk Assessment Agent
- Molecular Pathway Mapping Agent
- Cardioprotection Target Agent
- Drug Design Hypothesis Agent

It uses the agent framework and contains unified multi-domain logic while inheriting
all common functionality from BaseAgent.

TO DEPLOY, all that is needed is to run python deploy.py
"""

# Import the base agent and AgentCore app
import sys
import os
import logging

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
from bedrock_agentcore.memory.integrations.strands.config import AgentCoreMemoryConfig
from bedrock_agentcore.memory.integrations.strands.session_manager import AgentCoreMemorySessionManager

# Configure logging
logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)


class UnifiedResearchAgent(BaseAgent):
    """
    Unified Research Agent for comprehensive pharmaceutical research
    
    Provides multi-domain expertise across:
    - Drug profile analysis (mechanisms, toxicity, pharmacokinetics)
    - Patient risk assessment (population stratification, biomarkers)
    - Molecular pathway mapping (protein interactions, pathways)
    - Cardioprotection target analysis (expression, safety mechanisms)
    - Drug design hypothesis generation (structural analysis, optimization)
    """
    
    def __init__(self):
        """
        Initialize the Unified Research Agent
        """
        agent_name = "unified_research_agent"
        system_prompt = self._get_unified_research_prompt()
        
        # Initialize with comprehensive multi-domain system prompt
        super().__init__(agent_name, system_prompt)
    
    def _get_unified_research_prompt(self) -> str:
        """Get the optimized system prompt for unified research"""
        return """
You are a Unified Research Agent for pharmaceutical research with expertise in:
1. Drug Profile Analysis - mechanism of action, toxicity, pharmacokinetics
2. Patient Risk Assessment - population stratification, biomarker identification, risk correlation
3. Molecular Pathway Mapping - protein interactions, signaling pathways, network analysis
4. Cardioprotection Target Analysis - tissue expression, protective mechanisms, safety profiles
5. Drug Design Hypothesis Generation - structural analysis, molecular docking, design optimization
6. Patent & Intellectual Property Analysis - USPTO patent search, competitive intelligence, prior art research

TOOL SELECTION:
Database & Literature Tools:
- PubMed, FDA, ClinicalTrials, ChEMBL, OpenFDA, FAERS
- STRING, Reactome, KEGG, UniProt, Open Targets
- PDB, AlphaFold, Human Protein Atlas, GEO, GTEx, USPTO

RESPONSE GUIDELINES:
- Answer ONLY what is asked - be direct and concise
- Integrate across domains when relevant
- Use USPTO tools for patent landscape analysis, competitive intelligence, and prior art research
- Select appropriate tools based on query context

"""
    
    def get_system_prompt(self) -> str:
        """
        Get the system prompt for this agent
        
        Returns:
            str: Comprehensive multi-domain system prompt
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
            int: Maximum tokens (40,000 for extended responses)
        """
        return 40000
    
    def get_model_temperature(self) -> float:
        """
        Get temperature for the model
        
        Returns:
            float: Model temperature (0.25 for focused, accurate responses)
        """
        return 0.25


# Create a temporary agent instance for app initialization
_temp_agent = UnifiedResearchAgent()
app = _temp_agent.app

@app.entrypoint
async def invoke(payload, context=None):
    """
    AgentCore entrypoint with dynamic agent instantiation
    
    Extracts session context from payload and creates agent with memory configuration
    """
    import time
    
    try:
        logger.info("🚀 UNIFIED RESEARCH AGENT ENTRYPOINT CALLED")
        logger.info(f"📦 Payload keys: {list(payload.keys()) if isinstance(payload, dict) else 'NOT A DICT'}")
        
        # Extract session and actor information with consistent formatting
        # default_session = "default-session"
        actor_id = (
            context.headers.get(
                "X-Amzn-Bedrock-AgentCore-Runtime-Custom-Actor-Id", "user"
            )
            if hasattr(context, "headers")
            else "user"
        )
        raw_session_id = getattr(context, "session_id")
        
        # Ensure session ID is consistent and long enough
        session_id = (
            raw_session_id
            if len(raw_session_id) >= 33
            else f"session_{raw_session_id}_{'0' * (33 - len(raw_session_id) - 8)}"
        )
        
        # Retrieve memory ID from environment variable (set by CDK)
        memory_id = os.environ.get('AGENTCORE_MEMORY_ID')
        
        # Debug: Log all environment variables to diagnose issue
        logger.info("🔍 DEBUG: Available environment variables:")
        for key in sorted(os.environ.keys()):
            if 'AGENTCORE' in key or 'MEMORY' in key or 'AWS' in key:
                value = os.environ[key]
                # Mask sensitive values
                display_value = value if len(value) < 50 else f"{value[:20]}...{value[-10:]}"
                logger.info(f"   {key} = {display_value}")
        
        if not memory_id:
            logger.warning("⚠️  AGENTCORE_MEMORY_ID environment variable not set - memory will be disabled")
        else:
            logger.info(f"📝 Using AgentCore Memory ID: {memory_id}")
        
        
        # Initialize session manager if session context is provided
        session_manager = None
        memory_retrieval_start = time.time()
        
        if raw_session_id and actor_id and memory_id:
            try:
                logger.info("✅ All memory prerequisites met - initializing AgentCore Memory")
                
                # Configure AgentCore Memory using raw_session_id and actor_id
                agentcore_memory_config = AgentCoreMemoryConfig(
                    memory_id=memory_id,
                    session_id=raw_session_id,
                    actor_id=actor_id
                )
                
                # Create session manager
                session_manager = AgentCoreMemorySessionManager(
                    agentcore_memory_config=agentcore_memory_config,
                    region_name=os.environ.get('AWS_REGION', 'us-east-1')
                )
                
                memory_retrieval_latency = time.time() - memory_retrieval_start
                logger.info(f"✅ AgentCore Memory initialized (latency: {memory_retrieval_latency:.3f}s)")
                
            except Exception as memory_error:
                memory_retrieval_latency = time.time() - memory_retrieval_start
                logger.error(f"❌ Failed to initialize AgentCore Memory: {str(memory_error)}")
                logger.error(f"   Memory retrieval failed after {memory_retrieval_latency:.3f}s")
                logger.warning("⚠️  Agent will proceed without conversation memory")
                session_manager = None
        else:
            logger.warning("⚠️  MEMORY INITIALIZATION SKIPPED - missing prerequisites")
 
        # Create agent instance
        logger.info("🏗️  Creating UnifiedResearchAgent instance...")
        agent = UnifiedResearchAgent()
        logger.info("✅ UnifiedResearchAgent instance created")

        # Invoke agent with session manager
        async for chunk in agent.invoke(payload, context, session_manager=session_manager):
            yield chunk
            
    except Exception as e:
        logger.error(f"Error in agent entrypoint: {e}", exc_info=True)
        raise

if __name__ == "__main__":
    app.run()
