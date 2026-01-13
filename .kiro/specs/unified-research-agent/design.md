# Design Document

## Overview

The Unified Research Agent consolidates five specialized pharmaceutical research agents into a single, comprehensive agent that can handle all aspects of drug discovery research. By leveraging a sophisticated system prompt and the AgentCore Database Gateway, the unified agent provides seamless access to all biomedical tools while maintaining the analytical depth of specialized agents.

The design follows the established base agent framework pattern, ensuring consistency with existing agents while introducing a more comprehensive system prompt that enables multi-domain expertise within a single agent instance.

## Architecture

### High-Level Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                  Unified Research Agent                      │
│  ┌───────────────────────────────────────────────────────┐  │
│  │              Comprehensive System Prompt              │  │
│  │  • Drug Profile Analysis Capabilities                 │  │
│  │  • Patient Risk Assessment Capabilities               │  │
│  │  • Molecular Pathway Mapping Capabilities             │  │
│  │  • Cardioprotection Target Capabilities               │  │
│  │  • Drug Design Hypothesis Capabilities                │  │
│  └───────────────────────────────────────────────────────┘  │
│                            ↓                                 │
│  ┌───────────────────────────────────────────────────────┐  │
│  │              BaseAgent Framework                      │  │
│  │  • Configuration Management                           │  │
│  │  • Observability (Logging, Metrics, Tracing)          │  │
│  │  • Error Handling & Fallback                          │  │
│  │  • Request Processing Pipeline                        │  │
│  └───────────────────────────────────────────────────────┘  │
│                            ↓                                 │
│  ┌───────────────────────────────────────────────────────┐  │
│  │         AgentCore Database Gateway                    │  │
│  │  • All Biomedical Tools (FDA, ChEMBL, PubMed, etc.)  │  │
│  │  • Standardized Tool Interface                        │  │
│  │  • Rate Limiting & Caching                            │  │
│  └───────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
```

### Component Hierarchy

```python
UnifiedResearchAgent (inherits from BaseAgent)
    ├── System Prompt (Multi-Domain Expertise)
    │   ├── Drug Profile Analysis Domain
    │   ├── Patient Risk Assessment Domain
    │   ├── Pathway Mapping Domain
    │   ├── Cardioprotection Domain
    │   └── Drug Design Domain
    ├── Model Configuration
    │   ├── Claude 3.5 Haiku
    │   ├── Max Tokens: 10000
    │   └── Temperature: 0.25
    └── Gateway Integration (via BaseAgent)
        └── All Biomedical Tools
```

## Components and Interfaces

### 1. UnifiedResearchAgent Class

The main agent class that inherits from BaseAgent and provides unified pharmaceutical research capabilities.

```python
class UnifiedResearchAgent(BaseAgent):
    """
    Unified Research Agent for comprehensive pharmaceutical research
    
    Consolidates capabilities of:
    - Drug Profile Analysis Agent
    - Patient Risk Assessment Agent
    - Molecular Pathway Mapping Agent
    - Cardioprotection Target Agent
    - Drug Design Hypothesis Agent
    """
    
    def __init__(self):
        agent_name = "unified_research_agent"
        system_prompt = self._get_unified_research_prompt()
        super().__init__(agent_name, system_prompt)
    
    def _get_unified_research_prompt(self) -> str:
        """
        Comprehensive system prompt integrating all five specialized domains
        """
        # Detailed multi-domain prompt (see System Prompt Design section)
        pass
    
    def get_system_prompt(self) -> str:
        return self.system_prompt
    
    def get_agent_name(self) -> str:
        return self.agent_name
    
    def get_model_max_tokens(self) -> int:
        return 8192  # Consistent with other agents
    
    def get_model_temperature(self) -> float:
        return 0.25  # Focused, accurate responses
```

### 2. System Prompt Design

The system prompt is the core differentiator of the unified agent. It must:

1. **Establish Multi-Domain Expertise**: Clearly define the agent's capabilities across all five domains
2. **Provide Domain-Specific Guidance**: Include specific analytical approaches for each domain
3. **Enable Intelligent Tool Selection**: Guide the agent to select appropriate tools based on query context
4. **Maintain Response Quality**: Ensure focused, concise responses similar to specialized agents
5. **Support Cross-Domain Integration**: Enable synthesis of insights across multiple domains

#### System Prompt Structure

```
┌─────────────────────────────────────────────────────────┐
│ 1. Agent Identity & Core Capabilities                   │
│    - Define as unified pharmaceutical research agent    │
│    - List all five domain capabilities                  │
└─────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────┐
│ 2. Response Guidelines                                   │
│    - Focused, concise responses                         │
│    - Answer only what is asked                          │
│    - Integrate across domains when relevant             │
└─────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────┐
│ 3. Domain-Specific Capabilities                         │
│    A. Drug Profile Analysis                             │
│       - Mechanism of action analysis                    │
│       - Toxicity profiling                              │
│       - Pharmacokinetic assessment                      │
│    B. Patient Risk Assessment                           │
│       - Population stratification                       │
│       - Biomarker identification                        │
│       - Risk correlation analysis                       │
│    C. Molecular Pathway Mapping                         │
│       - Protein interaction mapping                     │
│       - Pathway analysis                                │
│       - Network analysis                                │
│    D. Cardioprotection Target Analysis                  │
│       - Expression analysis                             │
│       - Target identification                           │
│       - Safety mechanism discovery                      │
│    E. Drug Design Hypothesis Generation                 │
│       - Structural analysis                             │
│       - Molecular docking                               │
│       - Design optimization                             │
└─────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────┐
│ 4. Tool Selection Guidance                              │
│    - When to use drug databases                         │
│    - When to use clinical data sources                  │
│    - When to use pathway databases                      │
│    - When to use expression databases                   │
│    - When to use structural databases                   │
└─────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────┐
│ 5. Cross-Domain Integration                             │
│    - How to synthesize multi-domain insights            │
│    - When to combine findings from multiple domains     │
│    - How to present integrated recommendations          │
└─────────────────────────────────────────────────────────┘
```

### 3. Gateway Integration

The agent leverages the BaseAgent's gateway integration, which provides:

- **Automatic Gateway Connection**: Connects to AgentCore Database Gateway on initialization
- **Tool Discovery**: Automatically discovers all available biomedical tools
- **Fallback Handling**: Falls back to knowledge-based responses if gateway is unavailable
- **Error Recovery**: Continues operation even if specific tools fail

```python
# Gateway integration is handled by BaseAgent
# The unified agent simply inherits this functionality

# In BaseAgent.invoke():
# 1. Create gateway client
# 2. Discover available tools
# 3. Create Strands Agent with tools
# 4. Process request with tools
# 5. Fall back to no-tools mode if gateway fails
```

### 4. Request Processing Flow

```
User Query
    ↓
UnifiedResearchAgent.invoke()
    ↓
BaseAgent Request Pipeline
    ↓
┌─────────────────────────────────────┐
│ 1. Generate Request ID              │
│ 2. Start Observability Tracing      │
└─────────────────────────────────────┘
    ↓
┌─────────────────────────────────────┐
│ 3. Connect to Database Gateway      │
│    - Discover available tools       │
│    - Create tool list               │
└─────────────────────────────────────┘
    ↓
┌─────────────────────────────────────┐
│ 4. Create Strands Agent             │
│    - With unified system prompt     │
│    - With all gateway tools         │
│    - With Claude 3.5 Haiku model    │
└─────────────────────────────────────┘
    ↓
┌─────────────────────────────────────┐
│ 5. Process Query                    │
│    - Agent analyzes query           │
│    - Selects appropriate tools      │
│    - Executes tool calls            │
│    - Synthesizes response           │
└─────────────────────────────────────┘
    ↓
┌─────────────────────────────────────┐
│ 6. Stream Response                  │
│    - Show tool usage indicators     │
│    - Stream response chunks         │
│    - Log metrics and traces         │
└─────────────────────────────────────┘
    ↓
Response to User
```

## Data Models

### Agent Configuration

```python
{
    'agent_name': 'unified_research_agent',
    'bedrock_model_id': 'us.anthropic.claude-haiku-4-5-20251001-v1:0',
    'aws_region': 'us-east-1',
    'max_tokens': 8192,
    'temperature': 0.25,
    'gateway_timeout': 30,
    'max_retries': 3
}
```

### Request Payload

```python
{
    'prompt': str,  # User query
    'context': Optional[Dict],  # Additional context
    'request_id': str  # Generated by BaseAgent
}
```

### Response Structure

```python
{
    'response': str,  # Agent response
    'tools_used': List[str],  # Tools that were invoked
    'processing_time': float,  # Time in seconds
    'request_id': str,  # Request identifier
    'fallback_mode': bool  # Whether gateway was unavailable
}
```

## Error Handling

### Error Handling Strategy

The unified agent inherits comprehensive error handling from BaseAgent:

1. **Gateway Connection Failures**
   - Attempt to connect to Database Gateway
   - If connection fails, log error and enter fallback mode
   - Continue processing with knowledge-based responses
   - Inform user that external tools are unavailable

2. **Tool Execution Failures**
   - If a specific tool fails, log the error
   - Continue with other available tools
   - Provide response based on successful tool calls
   - Note any limitations in the response

3. **Model Failures**
   - Catch model invocation errors
   - Log detailed error information
   - Return user-friendly error message
   - Record failure metrics

4. **Timeout Handling**
   - Set timeout for gateway connections (30s default)
   - Set timeout for tool executions (configurable)
   - If timeout occurs, proceed with available data
   - Log timeout events for monitoring

### Error Recovery Flow

```
Error Occurs
    ↓
┌─────────────────────────────────────┐
│ Log Error with Context              │
│ - Error type                        │
│ - Request ID                        │
│ - Stack trace                       │
│ - Agent state                       │
└─────────────────────────────────────┘
    ↓
┌─────────────────────────────────────┐
│ Determine Recovery Strategy         │
│ - Gateway failure → Fallback mode   │
│ - Tool failure → Use other tools    │
│ - Model failure → Return error      │
└─────────────────────────────────────┘
    ↓
┌─────────────────────────────────────┐
│ Execute Recovery                    │
│ - Continue with available resources │
│ - Inform user of limitations        │
│ - Record recovery metrics           │
└─────────────────────────────────────┘
    ↓
Continue Processing or Return Error
```

## Testing Strategy

### Unit Tests

1. **Agent Initialization Tests**
   - Test successful initialization
   - Test configuration loading
   - Test system prompt generation
   - Test model parameter configuration

2. **System Prompt Tests**
   - Verify prompt includes all five domains
   - Verify response guidelines are present
   - Verify tool selection guidance is included
   - Verify cross-domain integration guidance is present

3. **Configuration Tests**
   - Test default configuration values
   - Test environment variable overrides
   - Test model parameter retrieval
   - Test agent name and description

### Integration Tests

1. **Gateway Integration Tests**
   - Test successful gateway connection
   - Test tool discovery
   - Test tool execution through gateway
   - Test fallback when gateway unavailable

2. **Multi-Domain Query Tests**
   - Test drug profile queries
   - Test patient risk queries
   - Test pathway mapping queries
   - Test cardioprotection queries
   - Test drug design queries
   - Test cross-domain queries

3. **Error Handling Tests**
   - Test gateway connection failure
   - Test tool execution failure
   - Test model invocation failure
   - Test timeout handling

### End-to-End Tests

1. **Complete Research Workflow Tests**
   - Test Herceptin cardiotoxicity analysis (multi-domain)
   - Test drug mechanism analysis (single domain)
   - Test patient stratification analysis (single domain)
   - Test pathway analysis (single domain)

2. **Performance Tests**
   - Test response time for simple queries
   - Test response time for complex multi-domain queries
   - Test concurrent request handling
   - Test tool execution parallelization

3. **Observability Tests**
   - Verify logging output
   - Verify metrics collection
   - Verify tracing data
   - Verify error logging

## Deployment Architecture

### Deployment Components

```
┌─────────────────────────────────────────────────────────┐
│ Unified Research Agent Package                          │
│                                                         │
│ ├── unified_research_agent.py (Main agent code)        │
│ ├── deploy.py (Deployment script)                      │
│ ├── requirements.txt (Dependencies)                    │
│ ├── .bedrock_agentcore.yaml (AgentCore config)         │
│ └── framework/ (Copied during deployment)              │
│     ├── base_agent.py                                  │
│     ├── utils.py                                       │
│     └── deploy_utils.py                                │
└─────────────────────────────────────────────────────────┘
```

### Deployment Process

1. **Pre-Deployment**
   - Copy framework files to agent directory
   - Validate configuration files
   - Check AWS credentials
   - Verify dependencies

2. **Deployment**
   - Package agent code and dependencies
   - Deploy to AWS Bedrock AgentCore
   - Configure IAM roles and permissions
   - Set up environment variables

3. **Post-Deployment**
   - Verify agent is accessible
   - Test basic functionality
   - Configure monitoring and alerts
   - Document deployment details

### Configuration Files

#### .bedrock_agentcore.yaml

```yaml
name: unified-research-agent
description: Unified pharmaceutical research agent with multi-domain expertise
runtime: python3.11
handler: unified_research_agent.invoke
memory: 2048
timeout: 300
environment:
  BEDROCK_MODEL_ID: us.anthropic.claude-haiku-4-5-20251001-v1:0
  AWS_REGION: us-east-1
  LOG_LEVEL: INFO
  GATEWAY_TIMEOUT: 30
  MAX_RETRIES: 3
```

#### requirements.txt

```
strands-agents>=0.1.0
bedrock-agentcore-runtime>=0.1.0
aws-lambda-powertools>=2.0.0
boto3>=1.28.0
```

## Monitoring and Observability

### Metrics

1. **Request Metrics**
   - `AgentInvocation`: Count of agent invocations
   - `ProcessingTimeWithTools`: Processing time when tools are available
   - `ProcessingTimeWithoutTools`: Processing time in fallback mode
   - `SuccessfulProcessing`: Count of successful requests
   - `FailedProcessing`: Count of failed requests

2. **Gateway Metrics**
   - `DatabaseGatewayConfigSuccess`: Successful gateway connections
   - `DatabaseGatewayFailure`: Failed gateway connections
   - `ToolsDiscovered`: Number of tools discovered
   - `FallbackProcessing`: Count of fallback mode activations

3. **Tool Usage Metrics**
   - `ToolExecutionCount`: Count per tool type
   - `ToolExecutionTime`: Execution time per tool
   - `ToolExecutionFailure`: Failed tool executions

### Logging

1. **Structured Logging**
   - Request ID for correlation
   - Agent name and version
   - Processing timestamps
   - Tool usage details
   - Error context

2. **Log Levels**
   - INFO: Normal operations, request processing
   - WARNING: Fallback mode, tool failures
   - ERROR: Critical failures, exceptions
   - DEBUG: Detailed execution flow (development only)

### Tracing

1. **Request Tracing**
   - End-to-end request flow
   - Gateway connection attempts
   - Tool execution spans
   - Model invocation spans
   - Error spans

2. **Performance Tracing**
   - Identify bottlenecks
   - Track tool execution times
   - Monitor model response times
   - Analyze fallback scenarios

## Security Considerations

### Authentication and Authorization

- Agent runs with IAM role permissions
- Gateway access controlled via IAM policies
- Tool access restricted to authorized services
- Secrets managed via AWS Secrets Manager

### Data Privacy

- No PII stored in logs (sanitized by BaseAgent)
- Tool responses cached securely
- Request/response data encrypted in transit
- Compliance with HIPAA/GDPR requirements

### Rate Limiting

- Gateway implements rate limiting per tool
- Agent respects tool-specific rate limits
- Retry logic with exponential backoff
- Circuit breaker for failing tools

## Performance Optimization

### Response Time Optimization

1. **Tool Selection Efficiency**
   - Agent selects only necessary tools
   - Avoids redundant tool calls
   - Leverages gateway caching

2. **Streaming Responses**
   - Stream response chunks as they're generated
   - Show tool usage indicators in real-time
   - Improve perceived responsiveness

3. **Parallel Tool Execution**
   - Gateway supports parallel tool calls
   - Agent can request multiple tools simultaneously
   - Reduces overall response time

### Resource Optimization

1. **Memory Management**
   - 2048 MB memory allocation
   - Efficient tool response handling
   - Cleanup after request completion

2. **Token Optimization**
   - 8192 max tokens for comprehensive responses
   - Efficient prompt engineering
   - Avoid unnecessary verbosity

3. **Connection Pooling**
   - Gateway maintains connection pools
   - Reuse connections across requests
   - Reduce connection overhead

## Future Enhancements

### Potential Improvements

1. **Adaptive System Prompts**
   - Dynamically adjust prompt based on query type
   - Learn from user feedback
   - Optimize for specific research workflows

2. **Enhanced Tool Orchestration**
   - Intelligent tool chaining
   - Automatic tool dependency resolution
   - Predictive tool pre-loading

3. **Multi-Turn Conversations**
   - Maintain conversation context
   - Support follow-up questions
   - Build on previous analyses

4. **Custom Domain Extensions**
   - Allow users to add custom domains
   - Support organization-specific tools
   - Enable domain-specific fine-tuning

5. **Advanced Analytics**
   - Track query patterns
   - Identify common research workflows
   - Optimize for frequent query types
