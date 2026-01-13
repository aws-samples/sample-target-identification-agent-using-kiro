# Unified Research Agent

A comprehensive pharmaceutical research agent that consolidates the capabilities of five specialized agents into a single, unified agent with multi-domain expertise.

## Overview

The Unified Research Agent provides expert-level analysis across all aspects of drug discovery and pharmaceutical research through a single interface. It intelligently selects and uses appropriate tools from the AgentCore Database Gateway based on query context.

### Consolidated Capabilities

This agent combines the expertise of:

1. **Drug Profile Analysis Agent** - Drug mechanisms, toxicity, pharmacokinetics
2. **Patient Risk Assessment Agent** - Population stratification, biomarkers, risk factors
3. **Molecular Pathway Mapping Agent** - Protein interactions, signaling pathways
4. **Cardioprotection Target Agent** - Tissue expression, safety mechanisms
5. **Drug Design Hypothesis Agent** - Structural analysis, molecular optimization

## Key Features

- **Multi-Domain Expertise**: Single agent handles all pharmaceutical research domains
- **Intelligent Tool Selection**: Automatically selects appropriate biomedical tools based on query
- **Cross-Domain Integration**: Seamlessly synthesizes insights across multiple domains
- **Comprehensive Tool Access**: Access to all biomedical databases through AgentCore Gateway
- **Focused Responses**: Maintains the concise, targeted response style of specialized agents

## Architecture

Built using the base agent framework:
- Inherits from `BaseAgent` for standardized functionality
- Connects to AgentCore Database Gateway for tool access
- Uses Claude 3.5 Haiku for reasoning and analysis
- Includes comprehensive observability (logging, metrics, tracing)

### CDK Infrastructure Integration

The agent is deployed via the `AgentcoreUnifiedResearchAgent` CDK construct which provides:
- Automatic gateway integration when deployed with the Database Gateway
- Dedicated Cognito M2M User Pool Client with client credentials flow for secure gateway communication
- Auto-created Cognito User Pool Domain for OAuth2 token endpoint (required for client_credentials flow)
- OAuth scopes configured via Resource Server for gateway access control
- IAM permissions for Lambda invocation, SSM parameter access, and Cognito authentication (InitiateAuth, DescribeUserPoolClient)
- Environment variable injection for gateway connection details including resource server ID and OAuth domain

## Available Tools

The agent has access to all biomedical tools through the Database Gateway:

### Drug & Clinical Data
- FDA Drug Database
- ClinicalTrials.gov
- ChEMBL
- OpenFDA Adverse Events
- FAERS

### Pathway & Interaction Data
- STRING Protein Database
- Reactome Pathway Database
- KEGG Pathway Database

### Expression & Safety Data
- Human Protein Atlas
- GEO (Gene Expression Omnibus)
- GTEx Portal
- UniProt
- Open Targets Platform

### Structural & Design Data
- PDB (Protein Data Bank)
- AlphaFold Database
- SwissDock
- ZINC Database
- PubChem

## Configuration

### Model Parameters
- **Model**: Claude Haiku 4.5 (`us.anthropic.claude-haiku-4-5-20251001-v1:0`)
- **Max Tokens**: 40,000 (extended responses for comprehensive analysis)
- **Temperature**: 0.25 (focused, accurate responses)
- **Top P**: None (explicitly disabled to avoid conflict with temperature)
- **Memory**: 2048 MB
- **Timeout**: 300 seconds

### Environment Variables
- `BEDROCK_MODEL_ID`: Bedrock model identifier
- `AWS_REGION`: AWS region (default: us-east-1)
- `LOG_LEVEL`: Logging level (default: INFO)
- `GATEWAY_TIMEOUT`: Gateway connection timeout (default: 30s)
- `MAX_RETRIES`: Maximum retry attempts (default: 3)
- `OBSERVABILITY_LEVEL`: Controls observability overhead (default: MINIMAL)
  - `MINIMAL`: Only critical metrics, no detailed tracing (best performance)
  - `STANDARD`: Standard logging and metrics
  - `DETAILED`: Full tracing and detailed logs (debugging)
- `TOOLS_CACHE_TTL`: Tool cache time-to-live in seconds (default: 300)

### Memory Configuration (Auto-injected by CDK)
- `AGENTCORE_MEMORY_ID`: AgentCore Memory resource ID for conversation persistence
  - **Required** for conversation history functionality
  - Automatically set by CDK when deployed with memory integration
  - If not set, agent will run without conversation memory (warning logged)
  - Example: `memory_target_id_dev-LrZ86V25DP`

### Gateway Integration Variables (Auto-injected by CDK)
When deployed via CDK with gateway integration, these are automatically configured:
- `AGENTCORE_GATEWAY_ID`: Gateway identifier for tool access
- `AGENTCORE_GATEWAY_URL`: Gateway MCP endpoint URL
- `AGENTCORE_GATEWAY_USER_POOL_ID`: Cognito User Pool ID for authentication
- `AGENTCORE_GATEWAY_CLIENT_ID`: Dedicated M2M App Client ID (with client secret for client credentials flow)
- `AGENTCORE_GATEWAY_AUTH_URL`: Cognito token endpoint URL
- `AGENTCORE_GATEWAY_RESOURCE_SERVER_ID`: Resource Server ID for OAuth scope construction
- `AGENTCORE_GATEWAY_OAUTH_DOMAIN`: Cognito User Pool domain prefix for OAuth2 token endpoint

## Deployment

### Prerequisites
- AWS credentials configured
- Python 3.11+
- Access to AWS Bedrock AgentCore
- AgentCore Database Gateway deployed

### Deploy via CDK (Recommended)

The agent is automatically deployed with gateway integration when using the CDK Backend stack:

```bash
# Deploy the full stack (includes gateway integration)
cdk deploy Backend
```

The CDK construct automatically:
- Builds the Docker image from the agent source
- Configures gateway connection environment variables
- Sets up Cognito M2M authentication
- Grants necessary IAM permissions

### Deploy the Agent Standalone

```bash
cd agents/unified-research-agent
python deploy.py --agent_name unified_research_agent
```

### Deploy with Custom Execution Role

```bash
python deploy.py --agent_name unified_research_agent --execution_role arn:aws:iam::ACCOUNT:role/ROLE_NAME
```

### Deploy with Specific Gateway

```bash
python deploy.py --agent_name unified_research_agent --gateway_id GATEWAY_ID
```

### Deploy with Performance Tuning

```bash
# Maximum performance (minimal observability)
OBSERVABILITY_LEVEL=MINIMAL python deploy.py --agent_name unified_research_agent

# Standard observability (balanced)
OBSERVABILITY_LEVEL=STANDARD python deploy.py --agent_name unified_research_agent

# Full debugging (detailed tracing)
OBSERVABILITY_LEVEL=DETAILED python deploy.py --agent_name unified_research_agent

# Custom tool cache TTL (in seconds)
TOOLS_CACHE_TTL=600 python deploy.py --agent_name unified_research_agent
```

## Usage Examples

### Drug Profile Analysis

```python
# Query about drug mechanism
"What is the mechanism of action of Herceptin?"

# Query about drug toxicity
"What are the main toxicity concerns for Herceptin?"
```

### Patient Risk Assessment

```python
# Query about patient populations
"Which patient populations are most vulnerable to Herceptin cardiotoxicity?"

# Query about biomarkers
"What genetic biomarkers predict Herceptin cardiotoxicity risk?"
```

### Molecular Pathway Mapping

```python
# Query about protein interactions
"What proteins interact with HER2 in cardiac tissue?"

# Query about pathways
"What signaling pathways are affected by HER2 inhibition?"
```

### Cardioprotection Analysis

```python
# Query about tissue expression
"How does HER2 expression differ between tumor and cardiac tissue?"

# Query about protective mechanisms
"What cardioprotective mechanisms could be targeted alongside HER2?"
```

### Drug Design Hypothesis

```python
# Query about structural modifications
"How could Herceptin be modified to reduce cardiac binding?"

# Query about alternative designs
"What alternative HER2-targeting approaches might have better cardiac safety?"
```

### Multi-Domain Queries

```python
# Comprehensive analysis
"Analyze Herceptin's cardiotoxicity risk and suggest safer targeting strategies"

# Integrated assessment
"Evaluate the safety profile of HER2 inhibition across patient populations and propose design improvements"
```

## Testing

### Run Basic Functionality Tests

```bash
python test_agent.py
```

This tests:
- Agent initialization
- Configuration loading
- System prompt generation
- Model parameters
- Domain coverage

### Test with Sample Queries

```python
# Test locally before deployment
if __name__ == "__main__":
    from unified_research_agent import agent
    
    test_query = "What is the mechanism of action of Herceptin?"
    response = agent.invoke({"prompt": test_query})
    print(response)
```

## Comparison with Multi-Agent Approach

### Unified Agent Advantages
- **Simpler Architecture**: Single agent instead of five + supervisor
- **Easier Deployment**: One deployment instead of six
- **Lower Latency**: No inter-agent communication overhead
- **Seamless Integration**: Natural cross-domain synthesis
- **Easier Maintenance**: Single codebase to update

### Multi-Agent Advantages
- **Specialized Optimization**: Each agent optimized for its domain
- **Parallel Processing**: Multiple agents can work simultaneously
- **Isolation**: Failures in one agent don't affect others
- **Granular Scaling**: Scale individual agents based on load

### When to Use Each

**Use Unified Agent when:**
- Queries frequently span multiple domains
- Simplicity and ease of maintenance are priorities
- Lower latency is important
- Resource efficiency is a concern

**Use Multi-Agent when:**
- Queries are domain-specific
- Parallel processing is beneficial
- Individual agent optimization is critical
- Fault isolation is important

## Performance Optimization

The agent has been optimized for efficient resource usage:

### System Prompt Optimization
- **Ultra-compact prompt**: ~150 tokens (85% reduction from original ~1000 tokens)
- **Focused response style**: Answers only what is asked
- **Minimal guidance**: Removed explicit tool selection rules (agent learns from context)
- **Preserved functionality**: All 5 domains and 18 tools accessible via gateway

### Configurable Observability
- **MINIMAL mode** (default): Only critical metrics, no detailed tracing
  - Best performance for production workloads
  - Saves 200-500ms per request
- **STANDARD mode**: Balanced logging and metrics
  - Good for monitoring production issues
- **DETAILED mode**: Full tracing and detailed logs
  - Use for debugging and development

### Tool Caching Strategy
- **Configurable TTL**: Tools cached for 5 minutes by default (adjustable via `TOOLS_CACHE_TTL`)
- **Persistent cache**: Survives across requests in warm Lambda containers
- **Fallback handling**: Graceful degradation if cache expires during request

### Expected Latency
- **Simple single-domain query**: 2-4 seconds
- **Multi-domain query**: 5-8 seconds
- **Complex cross-domain synthesis**: 10-15 seconds

### Cold Start Performance
- **Cold start time**: 2-3 seconds
- **Warm request time**: 2-4 seconds for simple queries

See [QUICK_WINS.md](./QUICK_WINS.md), [PERFORMANCE_ANALYSIS.md](./PERFORMANCE_ANALYSIS.md), and [OPTIMIZATIONS_IMPLEMENTED.md](./OPTIMIZATIONS_IMPLEMENTED.md) for additional optimization strategies and implementation details.

## Observability

The agent includes configurable observability based on the `OBSERVABILITY_LEVEL` environment variable:

### MINIMAL Mode (Default - Best Performance)
- **Metrics**: Only critical counters (AgentInvocation, ProcessingTimeOptimized)
- **Logging**: Errors and warnings only
- **Tracing**: Disabled
- **Use case**: Production workloads where performance is critical
- **Overhead**: ~50-100ms per request

### STANDARD Mode (Balanced)
- **Metrics**: Standard metrics (invocation counts, processing times, cache hits)
- **Logging**: Info-level logs with request context
- **Tracing**: Basic tracing without detailed spans
- **Use case**: Production monitoring and troubleshooting
- **Overhead**: ~200-300ms per request

### DETAILED Mode (Full Debugging)
- **Metrics**: All metrics including detailed breakdowns
- **Logging**: Debug-level logs with full context
- **Tracing**: End-to-end request tracing with all spans
  - Gateway connection spans
  - Tool execution spans
  - Model invocation spans
- **Use case**: Development and debugging
- **Overhead**: ~400-500ms per request

### Available Metrics
- `AgentInvocation`: Total invocation count
- `ProcessingTimeOptimized`: End-to-end processing time
- `GatewayConnectionTime`: Gateway connection duration (STANDARD+)
- `ToolExecutionTime`: Individual tool execution times (DETAILED)
- `CacheHitRate`: Tool cache hit percentage (STANDARD+)

## Error Handling

The agent includes robust error handling:

- **Gateway Failures**: Falls back to knowledge-based responses
- **Tool Failures**: Continues with available tools
- **Timeout Handling**: Graceful timeout with partial results
- **Model Failures**: Detailed error logging and user-friendly messages

## Logging

The agent framework uses CloudWatch-optimized logging with the following features:

- **Structured Format**: Timestamps, logger names, and log levels for easy filtering
- **Full Exception Traces**: Complete stack traces captured for debugging
- **Configurable Log Level**: Set via `LOG_LEVEL` environment variable (DEBUG, INFO, WARNING, ERROR)
- **Reduced Noise**: Third-party libraries (urllib3, botocore, boto3) set to WARNING level
- **CloudWatch Integration**: All logs output to stdout for automatic CloudWatch capture
- **Environment Variable Debugging**: Automatic logging of AGENTCORE, MEMORY, and AWS environment variables at startup for configuration troubleshooting

Log format: `YYYY-MM-DD HH:MM:SS - logger_name - LEVEL - message`

### Debug Logging

The agent automatically logs relevant environment variables at startup to help diagnose configuration issues:

```
🔍 DEBUG: Available environment variables:
   AGENTCORE_GATEWAY_ID = gateway-abc123
   AGENTCORE_GATEWAY_URL = https://gateway.example.com
   AGENTCORE_MEMORY_ID = memory_target_id_dev-LrZ86V25DP
   AWS_REGION = us-east-1
   ...
```

This debug output:
- Logs all environment variables containing `AGENTCORE`, `MEMORY`, or `AWS`
- Masks sensitive values longer than 50 characters (shows first 20 and last 10 characters)
- Helps identify missing or misconfigured environment variables
- Appears in CloudWatch Logs for production troubleshooting

## Troubleshooting

### Agent fails to initialize
- Check AWS credentials are configured
- Verify Python version is 3.11+
- Ensure framework directory is accessible

### Gateway connection fails
- Verify Database Gateway is deployed with a Cognito User Pool
- Check network connectivity
- Review IAM permissions (Lambda invoke, SSM read, Cognito InitiateAuth/DescribeUserPoolClient)
- Verify the dedicated M2M client was created (requires gateway.userPool to be present)
- Check `AGENTCORE_GATEWAY_*` environment variables are set, including `AGENTCORE_GATEWAY_RESOURCE_SERVER_ID`
- Review the debug environment variable output in CloudWatch logs to verify all gateway variables are present
- Verify OAuth scopes match the Resource Server configuration
- Agent will fall back to knowledge-based mode

### Tools not available
- Check gateway configuration
- Verify tool deployment
- Review gateway logs
- Agent will use available tools

### Performance issues
- Check `OBSERVABILITY_LEVEL` setting (use MINIMAL for best performance)
- Verify tool cache is working (check `TOOLS_CACHE_TTL`)
- Review CloudWatch metrics for bottlenecks
- Consider increasing Lambda memory if needed
- Review gateway connection performance

### Memory not working
- Verify `AGENTCORE_MEMORY_ID` environment variable is set
- Check CDK deployment included memory integration
- Review CloudWatch logs for memory initialization errors
- Check the debug environment variable output in logs to confirm `AGENTCORE_MEMORY_ID` is present
- Confirm IAM permissions include AgentCore Memory access
- Agent will log warning if memory ID is missing and continue without memory

### Deployment fails
- Verify execution role has required permissions
- Check region configuration (must be us-east-1)
- Review deployment logs
- Ensure all dependencies are available

## Development

### Project Structure

```
unified-research-agent/
├── unified_research_agent.py   # Main agent implementation
├── deploy.py                    # Deployment script
├── requirements.txt             # Python dependencies
├── .bedrock_agentcore.yaml     # AgentCore configuration
├── .dockerignore               # Docker ignore patterns
├── test_agent.py               # Basic functionality tests
└── README.md                   # This file
```

### Modifying the System Prompt

The system prompt is defined in `_get_unified_research_prompt()` method and has been heavily optimized for performance:

**Current prompt structure** (~150 tokens):
- Numbered domain expertise list (5 domains, 1 line each)
- Response guidelines (3 core principles: direct answers, cross-domain integration, context-based tool selection)
- No explicit tool selection rules (agent discovers tools via gateway)

**Optimization philosophy**:
- Minimal prompt = faster processing
- Agent relies on Claude's reasoning for tool selection
- Gateway provides tool discovery at runtime
- Domain descriptions provide sufficient context

**To modify**:
1. Edit the prompt in `unified_research_agent.py`
2. Keep it extremely concise to maintain low latency
3. Run tests to verify changes: `python test_agent.py`
4. Redeploy: `python deploy.py`

**Performance consideration**: Each 100 tokens added to the prompt increases latency by ~0.5-1 second. The current prompt is optimized to the minimum viable size.

### Adding New Capabilities

To add new domain capabilities:

1. Update the system prompt with new domain description
2. Add tool selection guidance for the new domain
3. Update cross-domain integration guidance
4. Add tests for the new capability
5. Update this README

## Support

For issues or questions:
- Review the troubleshooting section
- Check agent logs in CloudWatch
- Review gateway logs
- Consult the base agent framework documentation

## License

See project LICENSE file.
