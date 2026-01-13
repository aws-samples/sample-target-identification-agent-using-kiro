# Cardioprotection Target Agent

A specialized AI agent for analyzing cardioprotective mechanisms, tissue-specific expression patterns, and differential pathway effects between tumor and cardiac tissues.

## Overview

The Cardioprotection Target Agent is part of the Target Identification Platform's multi-agent system. It provides focused, evidence-based analysis of:

- Cardioprotective protein functions (e.g., ErbB4's role in cardiac function)
- Differential tissue expression (tumor vs cardiac tissue)
- Molecular mechanisms of cardioprotection
- Pathway effects on different cell types (tumor vs cardiomyocytes)
- Co-targeting strategies to preserve cardiac function
- ErbB family pathway analysis in cardiac context

## Sample Queries

The agent excels at answering questions like:

1. **"What is ErbB4's specific protective role in cardiac function?"**
   - Analyzes protein function, cardiac-specific expression, and cardioprotective mechanisms

2. **"Which proteins are co-expressed with HER2 in tumors but not in cardiac tissue?"**
   - Compares expression patterns between tumor and cardiac tissues

3. **"What molecular mechanisms underlie the cardioprotective effects of ErbB4?"**
   - Examines pathways, interactions, and downstream effects

4. **"How does ErbB pathway inhibition differentially affect tumor cells versus cardiomyocytes?"**
   - Analyzes cell-type specific effects and therapeutic windows

## Tools and Data Sources

The agent accesses biomedical databases through the AgentCore Gateway:

- **Human Protein Atlas**: Tissue-specific protein expression (cardiac vs tumor)
- **GEO (Gene Expression Omnibus)**: Gene expression datasets via NCBI E-utilities API
- **GTEx Portal**: Tissue-specific gene expression data
- **UniProt**: Protein function, annotation, and interactions
- **Open Targets Platform**: Target-disease associations and safety data

## System Prompt Design

The agent uses a focused system prompt that emphasizes:
- **Query-specific responses**: Answers only what is asked without unnecessary background
- **Data-driven analysis**: Direct, evidence-based insights from biomedical tools
- **Tool guidance**: Clear instructions on accessing AgentCore Gateway tools
- **Citation requirements**: Always reference which tools/databases were used
- **Tissue specificity**: Distinguish between tissue types and expression levels
- **Research context**: All analyses are for research purposes requiring experimental validation

The prompt is designed to produce concise, actionable responses for pharmaceutical researchers working on cardiac safety and target identification.

## Architecture

The agent follows the "Agents as Tools" pattern:

```
Medical Supervisor Agent
    ↓
Cardioprotection Target Tool
    ↓
Cardioprotection Target Agent
    ↓
AgentCore Gateway Tools
    ↓
External Biomedical APIs
```

## Deployment

### Prerequisites

- AWS CLI configured with appropriate credentials
- Python 3.9+
- Docker installed and running
- Access to AWS Bedrock AgentCore

### Deploy the Agent

```bash
cd agents/cardioprotection-target-agent
python deploy.py
```

The deployment script will:
1. Copy the framework directory
2. Build a Docker container
3. Push to ECR
4. Deploy to Bedrock AgentCore
5. **Automatically store the agent ARN in Parameter Store** at `/agents/cardioprotection_target_agent_arn`
6. Return the agent ARN

**No manual Parameter Store configuration needed!** The script automatically stores the agent ARN, making it immediately accessible to the Medical Supervisor Agent.

### Deploy Medical Supervisor Agent

After deploying the Cardioprotection Target Agent, redeploy the Medical Supervisor Agent to register the new tool:

```bash
cd agents/medical-supervisor-agent
python deploy.py
```

## Testing

### Direct Agent Testing

Test the agent directly with sample queries:

```bash
export CARDIO_AGENT_ARN="your-agent-arn"
python test_agent.py
```

Or pass the ARN as an argument:

```bash
python test_agent.py --agent-arn "your-agent-arn"
```

The test script includes:
- **Explicit region configuration** (us-east-1) for consistent behavior
- **Unique session IDs** for each test invocation to prevent session conflicts
- **SSE response parsing** for proper handling of streaming responses
- **Comprehensive error handling** with detailed error messages
- **Performance metrics** including response times and success rates

### Testing Through Medical Supervisor

Test the agent through the Medical Supervisor:

```bash
# The supervisor will automatically route cardioprotection queries
# to the Cardioprotection Target Agent
```

## Configuration

### Agent Configuration

- **Model**: Claude 3.5 Haiku (default, configurable via BEDROCK_MODEL_ID environment variable)
- **Max Tokens**: 8,192
- **Temperature**: 0.25 (for focused, accurate responses)
- **Region**: us-east-1

### System Prompt

The agent uses a specialized system prompt that:
- Focuses on cardioprotection-specific queries
- Provides guidance on using AgentCore Gateway tools
- Emphasizes focused, evidence-based responses without unnecessary background
- Requires citation of tools/databases used in analysis
- Distinguishes between RNA and protein expression data
- Highlights differential expression patterns (tumor vs cardiac)

## Integration with Medical Supervisor

The Cardioprotection Target Agent is registered as a tool in the Medical Supervisor Agent:

```python
@tool
def cardioprotection_target_tool(query: str) -> str:
    """
    Analyze cardioprotective mechanisms and tissue-specific expression patterns.
    """
    # Invokes the Cardioprotection Target Agent
```

The Medical Supervisor routes queries to this agent when they involve:
- Cardioprotective mechanisms
- Tissue-specific expression analysis
- Differential pathway effects
- Co-targeting strategies

## Development

### Project Structure

```
cardioprotection-target-agent/
├── cardioprotection_agent.py    # Main agent implementation
├── deploy.py                     # Deployment script
├── requirements.txt              # Python dependencies
├── test_agent.py                 # Test script
├── .bedrock_agentcore.yaml      # AgentCore configuration
├── .dockerignore                 # Docker ignore rules
└── README.md                     # This file
```

### Key Components

- **CardioprotectionAgent**: Main agent class inheriting from BaseAgent
- **System Prompt**: Specialized prompt for cardioprotection analysis
- **Tool Integration**: Accesses biomedical tools (Human Protein Atlas, GEO, GTEx, UniProt, Open Targets) through AgentCore Gateway

## Troubleshooting

### Agent Not Found

If the Medical Supervisor can't find the agent:
1. Verify the agent ARN is stored in Parameter Store
2. Check IAM permissions for Parameter Store access
3. Ensure the agent is deployed and running

### Tool Access Issues

If the agent can't access gateway tools:
1. Verify the AgentCore Gateway is configured
2. Check that tools are registered on the gateway
3. Ensure IAM roles have appropriate permissions

### Response Quality Issues

If responses are not focused enough:
1. Review the system prompt
2. Adjust temperature (currently 0.25)
3. Modify max_tokens if needed

## Contributing

When modifying the agent:
1. Update the system prompt for new capabilities
2. Test with all 4 sample queries
3. Verify integration with Medical Supervisor
4. Update this README with changes

## License

Part of the Target Identification Platform.
