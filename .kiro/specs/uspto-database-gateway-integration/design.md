# Design Document

## Overview

The USPTO Database Gateway Integration consolidates the standalone USPTO Patent Search Tool into the unified Database Gateway Lambda function. This integration enables pharmaceutical researchers to access USPTO patent data alongside 30+ other biomedical databases through a single AgentCore Gateway endpoint. The design preserves all existing USPTO functionality while eliminating duplicate infrastructure and providing a consistent interface for multi-database research workflows.

## Architecture

### High-Level Architecture

```
AI Agents → AWS Bedrock AgentCore Gateway → Database Gateway Lambda → USPTO API
                                          ├─→ UniProt API
                                          ├─→ ChEMBL API
                                          ├─→ STRING API
                                          └─→ 30+ other databases
```

### Current State (Before Integration)

```
lib/stacks/backend/
├── agentcore-database-gateway/          # Unified gateway for 30+ databases
│   ├── index.ts                         # CDK stack
│   └── tool-schema.json                 # Tool definitions
├── agentcore-uspto-tool.ts              # Standalone USPTO CDK stack
└── agentcore-tools/
    └── uspto-patent-search/             # Standalone USPTO Lambda
        ├── index.py                     # USPTO Lambda handler
        ├── tool-schema.json             # USPTO tool definitions
        └── requirements.txt

gateways/database/function/
├── lambda_function.py                   # Database gateway handler
├── database.py                          # 30+ database query functions
└── requirements.txt
```

### Target State (After Integration)

```
lib/stacks/backend/
├── agentcore-database-gateway/          # Unified gateway for ALL databases
│   ├── index.ts                         # CDK stack (updated)
│   └── tool-schema.json                 # Tool definitions (includes USPTO)
└── agentcore-tools/
    └── uspto-patent-search/             # DEPRECATED - to be removed
        └── README.md                    # Migration notice

gateways/database/function/
├── lambda_function.py                   # Database gateway handler (updated)
├── database.py                          # 30+ database functions + USPTO
├── uspto_client.py                      # USPTO API client (migrated)
└── requirements.txt                     # Updated dependencies
```

## Components and Interfaces

### 1. USPTO Query Function (in database.py)

Following the same pattern as other database tools (query_uniprot, query_chembl, etc.), USPTO will be implemented as a single function in `database.py` without a separate client class:

```python
def query_uspto(
    prompt: Optional[str] = None,
    search_query: Optional[str] = None,
    drug_name: Optional[str] = None,
    inventor_name: Optional[str] = None,
    assignee_name: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    filing_days_in_past: Optional[int] = None,
    limit: int = 25
) -> Dict[str, Any]:
    """
    Query USPTO patent database with flexible search parameters.
    
    Supports both natural language queries (via prompt) and structured searches
    (via specific parameters like drug_name, inventor_name, etc.)
    
    Args:
        prompt: Natural language query (e.g., "Find patents for cancer drugs filed by Pfizer")
        search_query: Direct search query string
        drug_name: Specific drug or compound name
        inventor_name: Inventor name
        assignee_name: Assignee or company name
        start_date: Start date for filing date range (YYYY-MM-DD)
        end_date: End date for filing date range (YYYY-MM-DD)
        filing_days_in_past: Filter to patents filed within last N days
        limit: Maximum results (default: 25, max: 100)
    
    Returns:
        Dict containing patent search results with agent-friendly summaries
    """
    # Implementation follows same pattern as query_uniprot, query_chembl, etc.
    # - Use LLM to parse natural language prompts
    # - Execute USPTO API search
    # - Process and format results
    # - Return structured response
```

### 2. Implementation Pattern (Following Other Database Tools)

The USPTO function will follow the exact same pattern as `query_uniprot`, `query_chembl`, and other database tools:

```python
def query_uspto(
    prompt: Optional[str] = None,
    search_query: Optional[str] = None,
    drug_name: Optional[str] = None,
    inventor_name: Optional[str] = None,
    assignee_name: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    filing_days_in_past: Optional[int] = None,
    limit: int = 25
) -> Dict[str, Any]:
    """
    Query USPTO patent database with flexible search parameters.
    
    Supports both natural language queries (via prompt) and structured searches.
    """
    # USPTO API configuration
    base_url = "https://api.uspto.gov/api/v1/patent/applications/search"
    api_key = os.environ.get("USPTO_API_KEY", "")
    
    if not api_key:
        return {"error": "USPTO_API_KEY environment variable not configured"}
    
    # If using natural language prompt, parse with LLM (optional - can implement later)
    if prompt:
        # Could use _query_llm_for_api() to convert prompt to structured query
        # For now, treat prompt as search_query
        search_query = prompt
    
    # Build USPTO API query based on parameters
    query_string = None
    date_filter = None
    
    if drug_name:
        query_string = f'"{drug_name}"'
    elif inventor_name:
        query_string = f'"{inventor_name}"'
    elif assignee_name:
        query_string = f'"{assignee_name}"'
    elif search_query:
        query_string = f'"{search_query}"' if " " in search_query else search_query
    else:
        return {
            "success": False,
            "error": "At least one search parameter must be provided",
            "supported_parameters": ["prompt", "search_query", "drug_name", "inventor_name", "assignee_name", "start_date/end_date"]
        }
    
    # Handle date filtering
    if start_date and end_date:
        date_filter = {
            "field": "applicationMetaData.effectiveFilingDate",
            "valueFrom": start_date,
            "valueTo": end_date
        }
    elif filing_days_in_past:
        end_date = datetime.now().date()
        start_date = end_date - timedelta(days=filing_days_in_past)
        date_filter = {
            "field": "applicationMetaData.effectiveFilingDate",
            "valueFrom": str(start_date),
            "valueTo": str(end_date)
        }
    
    # Execute USPTO API request
    payload = {
        "q": query_string,
        "pagination": {"offset": 0, "limit": min(limit, 100)}
    }
    if date_filter:
        payload["rangeFilters"] = [date_filter]
    
    try:
        response = requests.post(
            base_url,
            json=payload,
            headers={"X-API-KEY": api_key},
            timeout=30
        )
        response.raise_for_status()
        results = response.json()
        
        # Process and format results (similar to other database tools)
        return _format_uspto_results(results, query_string)
        
    except Exception as e:
        return {
            "success": False,
            "error": f"USPTO API request failed: {str(e)}",
            "query_parameters": {k: v for k, v in locals().items() if v is not None}
        }

def _format_uspto_results(results: Dict, query: str) -> Dict:
    """Format USPTO results into agent-friendly structure"""
    # Process patent records and generate summaries
    # Similar to how other database tools format their results
    pass
```

**Key Simplifications:**
1. **No separate client class** - just a function in `database.py`
2. **No separate module** - no `uspto_client.py` file needed
3. **Follows established pattern** - same structure as `query_uniprot`, `query_chembl`
4. **Simpler to maintain** - all logic in one place
5. **Optional LLM integration** - can add natural language parsing later if needed

### 3. Lambda Handler Updates (lambda_function.py)

Add USPTO tool routing to the existing handler:

```python
def lambda_handler(event, context):
    """Lambda handler for the Database Gateway"""
    try:
        # Get the tool name from the context
        tool_name = context.client_context.custom['bedrockAgentCoreToolName']
        
        # Remove any prefix from tool name if present
        delimiter = "___"
        if delimiter in tool_name:
            tool_name = tool_name[tool_name.index(delimiter) + len(delimiter):]
        
        # Route to the appropriate function based on tool name
        if tool_name == 'query_uniprot':
            result = query_uniprot(...)
        # ... existing database routing ...
        elif tool_name == 'query_uspto':
            result = query_uspto(
                search_query=event.get('search_query'),
                drug_name=event.get('drug_name'),
                inventor_name=event.get('inventor_name'),
                assignee_name=event.get('assignee_name'),
                start_date=event.get('start_date'),
                end_date=event.get('end_date'),
                filing_days_in_past=event.get('filing_days_in_past'),
                limit=event.get('limit', 25)
            )
        else:
            return {
                'statusCode': 400,
                'body': json.dumps({
                    'error': f'Unknown tool: {tool_name}',
                    'available_tools': [
                        # ... existing tools ...
                        'query_uspto'
                    ]
                })
            }
        
        # Return successful response
        return {
            'statusCode': 200,
            'body': json.dumps(result) if isinstance(result, dict) else str(result)
        }
        
    except Exception as e:
        logger.error(f"Error in lambda_handler: {str(e)}")
        return {
            'statusCode': 500,
            'body': json.dumps({
                'error': f'Internal server error: {str(e)}',
                'tool_name': tool_name if 'tool_name' in locals() else 'unknown'
            })
        }
```

### 4. Tool Schema Updates (tool-schema.json)

Add single USPTO tool definition to the Database Gateway schema:

```json
{
  "name": "query_uspto",
  "description": "Query the USPTO patent database for patent applications and grants. Supports searching by drug/compound name, inventor, assignee, date range, or general search terms. Returns patent information including titles, inventors, assignees, filing dates, and technology classifications with agent-friendly summaries and insights.",
  "inputSchema": {
    "type": "object",
    "properties": {
      "search_query": {
        "type": "string",
        "description": "General search query for patents (e.g., 'aspirin', 'cancer treatment', 'CRISPR gene editing')"
      },
      "drug_name": {
        "type": "string",
        "description": "Specific drug or compound name to search for (e.g., 'ibuprofen', 'trastuzumab')"
      },
      "inventor_name": {
        "type": "string",
        "description": "Inventor name to search for (useful for tracking individual researcher patent portfolios)"
      },
      "assignee_name": {
        "type": "string",
        "description": "Assignee or company name to search for (useful for competitive intelligence and patent landscape analysis)"
      },
      "start_date": {
        "type": "string",
        "description": "Start date for filing date range filter in YYYY-MM-DD format (must be used with end_date)"
      },
      "end_date": {
        "type": "string",
        "description": "End date for filing date range filter in YYYY-MM-DD format (must be used with start_date)"
      },
      "filing_days_in_past": {
        "type": "integer",
        "description": "Filter to patents filed within the last N days (alternative to start_date/end_date)"
      },
      "limit": {
        "type": "integer",
        "description": "Maximum number of results to return (default: 25, max: 100)"
      }
    },
    "required": []
  }
}
```

## Data Models

### Patent Search Response

```python
@dataclass
class PatentResult:
    application_number: str
    title: str
    inventors: List[str]
    assignees: List[str]
    filing_date: str
    status: str
    classification_codes: List[str]
    relevance_score: float
    agent_insights: Dict[str, Any]

@dataclass
class PatentSearchResponse:
    success: bool
    tool_name: str
    query_parameters: Dict[str, Any]
    total_results: int
    results: List[PatentResult]
    agent_summary: Dict[str, Any]
    insights: List[str]
    recommendations: List[str]
    timestamp: str
```

### Agent-Friendly Summary

```python
@dataclass
class PatentSummary:
    total_patents: int
    search_query: str
    search_type: str
    top_technology_areas: List[str]
    top_assignees: List[str]
    average_relevance_score: float
```

### Patent Insights

```python
@dataclass
class PatentInsights:
    technology_area: str          # Pharmaceutical Preparations, Biotechnology, etc.
    innovation_level: str         # Significant, Standard
    commercial_potential: str     # High, Medium, Low
```

## Error Handling

### Error Categories

1. **Configuration Errors**: Missing USPTO API key, invalid configuration
2. **Input Validation Errors**: Invalid date formats, missing required parameters
3. **API Communication Errors**: USPTO API timeouts, rate limiting, service unavailable
4. **Data Processing Errors**: Malformed API responses, parsing failures

### Error Response Format

Following the Database Gateway standard:

```python
{
    "success": False,
    "tool_name": "query_uspto_by_drug",
    "error": "USPTO API request failed: Connection timeout",
    "error_category": "CONNECTION_ERROR",
    "suggestions": [
        "Check internet connectivity",
        "Retry the request after a brief delay",
        "Verify USPTO API service is available"
    ],
    "query_parameters": {"drug_name": "aspirin", "limit": 25},
    "timestamp": "2025-01-09T10:30:00Z"
}
```

### Retry Logic

- Exponential backoff for rate-limited requests (429 status)
- Maximum 3 retry attempts for transient failures (500, 502, 503, 504)
- Circuit breaker pattern for persistent API failures
- Rate limiting delay of 0.1 seconds between requests

## Testing Strategy

### Unit Tests

Test files to be created in `gateways/database/function/`:

1. **test_uspto_client.py**: Test USPTO client functionality
   - Test search methods with mocked API responses
   - Test result processing and formatting
   - Test error handling for various failure scenarios
   - Test relevance score calculation

2. **test_database_uspto.py**: Test database module USPTO functions
   - Test query_uspto_by_drug with various inputs
   - Test query_uspto_by_inventor with edge cases
   - Test query_uspto_by_assignee with multiple results
   - Test query_uspto_by_date_range with invalid dates
   - Test query_uspto with optional parameters

3. **test_lambda_uspto_routing.py**: Test Lambda handler routing
   - Test tool name extraction and routing
   - Test parameter passing to USPTO functions
   - Test response formatting
   - Test error handling in handler

### Integration Tests

1. **test_uspto_integration.py**: End-to-end integration tests
   - Test actual USPTO API calls (with rate limiting)
   - Test complete workflow from Lambda event to response
   - Test AgentCore Gateway invocation format
   - Test error scenarios with real API

### Test Data

```python
TEST_CASES = {
    "drug_searches": [
        {"drug_name": "aspirin", "expected_min_results": 10},
        {"drug_name": "ibuprofen", "expected_min_results": 5},
        {"drug_name": "trastuzumab", "expected_min_results": 1}
    ],
    "inventor_searches": [
        {"inventor_name": "Smith", "expected_min_results": 1}
    ],
    "assignee_searches": [
        {"assignee_name": "Pfizer", "expected_min_results": 10},
        {"assignee_name": "Genentech", "expected_min_results": 5}
    ],
    "date_ranges": [
        {"start_date": "2023-01-01", "end_date": "2023-12-31"},
        {"start_date": "2024-01-01", "end_date": "2024-12-31"}
    ],
    "invalid_inputs": [
        {"drug_name": ""},  # Empty string
        {"start_date": "invalid", "end_date": "2024-01-01"},  # Invalid date
        {"limit": 1000}  # Exceeds max limit
    ]
}
```


## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system-essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

### Property 1: USPTO Tool Routing Correctness
*For any* USPTO tool invocation (query_uspto_by_drug, query_uspto_by_inventor, query_uspto_by_assignee, query_uspto_by_date_range, query_uspto), when the Lambda handler receives the invocation, it should correctly route to the corresponding USPTO query function and return a successful response.
**Validates: Requirements 1.1, 7.1, 7.2**

### Property 2: Response Format Consistency
*For any* successful database query (USPTO or other databases), the response structure should contain the same top-level keys (success, tool_name, query_parameters, results, timestamp) regardless of which database is queried.
**Validates: Requirements 1.2, 7.3**

### Property 3: Error Isolation
*For any* USPTO API failure, other database tools (UniProt, ChEMBL, STRING, etc.) should continue to function normally and return successful responses when queried.
**Validates: Requirements 1.3**

### Property 4: Multi-Database Session Support
*For any* sequence of database queries, USPTO queries should be successfully executable before, after, and interleaved with queries to other databases in the same session.
**Validates: Requirements 1.4**

### Property 5: Functionality Preservation
*For any* USPTO search operation (drug, inventor, assignee, date range, general), the integrated version should produce equivalent results to the standalone version when given the same inputs.
**Validates: Requirements 2.1, 2.3**

### Property 6: Error Handling Consistency
*For any* error condition (invalid input, API failure, timeout), USPTO functions should return error responses with the same structure (success=false, error, error_category, suggestions) as other database functions.
**Validates: Requirements 2.4, 7.4**

### Property 7: Parameter Naming Consistency
*For any* tool definition in the tool schema, parameter names for common concepts (like result limits) should be consistent across all database tools (e.g., all use "limit" not a mix of "limit", "max_results", "count").
**Validates: Requirements 3.3**

### Property 8: Drug Search Completeness
*For any* drug name query, if patents are found, each result should contain all required fields: application_number, title, inventors (list), assignees (list), filing_date, status, classification_codes (list), relevance_score.
**Validates: Requirements 4.1, 4.2**

### Property 9: Relevance Scoring
*For any* USPTO search with multiple results, all results should include a relevance_score field with a numeric value between 0 and 10, and results should be sorted in descending order by relevance_score.
**Validates: Requirements 4.4**

### Property 10: Assignee Search Accuracy
*For any* assignee name query that returns results, all returned patents should list the queried assignee name (or a close variant) in their assignees list.
**Validates: Requirements 5.1**

### Property 11: Inventor Search Accuracy
*For any* inventor name query that returns results, all returned patents should list the queried inventor name (or a close variant) in their inventors list.
**Validates: Requirements 5.2**

### Property 12: Metadata Completeness
*For any* successful patent search result, the response should include both patent metadata (application_number, title, filing_date, status) and technology classifications (classification_codes list).
**Validates: Requirements 5.3**

### Property 13: Date Range Filtering
*For any* date range query with valid start_date and end_date, all returned patents should have filing_date values that fall within the specified range (inclusive).
**Validates: Requirements 6.1, 6.3**

### Property 14: Date Validation
*For any* date range query with invalid date formats (not YYYY-MM-DD), the system should return an error response with success=false and an error message indicating the correct date format.
**Validates: Requirements 6.2**

### Property 15: Result Limit Enforcement
*For any* USPTO query with a specified limit parameter, the number of results returned should not exceed the specified limit, and should not exceed the maximum limit of 100 regardless of the requested limit.
**Validates: Requirements 6.4**

### Property 16: Summary Presence
*For any* successful USPTO search that returns results, the response should include an agent_summary field containing summary statistics (total_patents, search_query, search_type, top_technology_areas, top_assignees).
**Validates: Requirements 9.1**

### Property 17: Insights Generation
*For any* successful USPTO search that returns multiple results (>1), the response should include an insights field containing analysis of technology areas and top assignees.
**Validates: Requirements 9.2**

### Property 18: CPC Code Interpretation
*For any* patent result that includes CPC classification codes, the agent_insights should include a technology_area field that maps the CPC codes to human-readable categories (e.g., "A61K" → "Pharmaceutical Preparations").
**Validates: Requirements 9.3**

### Property 19: Recommendations Presence
*For any* successful USPTO search response, the response should include a recommendations field containing a non-empty list of actionable next steps for patent analysis.
**Validates: Requirements 9.4**

## Security Considerations

### API Security

1. **API Key Management**: 
   - ⚠️ **CRITICAL SECURITY ISSUE**: A hardcoded USPTO API key currently exists in the CDK stack as a fallback
   - **Location**: `lib/stacks/backend/agentcore-database-gateway/index.ts:120`
   - **Current Code**: `USPTO_API_KEY: process.env.USPTO_API_KEY || "naodxkbhcbsmypujpqjszfkowkpsbl"`
   - **REQUIRED ACTION**: Remove hardcoded fallback before production deployment
   - **NEVER** hardcode API keys in source code - this is a temporary development configuration only
   - No API keys should be logged or exposed in error messages
   - Support for key rotation without code changes
   - **Recommended**: Use AWS Secrets Manager with automatic rotation for production
   - See task 5.4 in tasks.md for remediation steps

2. **Input Sanitization**:
   - Validate all user inputs before passing to USPTO API
   - Sanitize search queries to prevent injection attacks
   - Validate date formats and ranges

3. **Rate Limiting**:
   - Implement client-side rate limiting (0.1s delay between requests)
   - Respect USPTO API rate limits
   - Exponential backoff for rate-limited responses

### AWS Security

1. **IAM Roles**: Minimal permissions following principle of least privilege
2. **VPC Configuration**: Lambda deployed in VPC if required for network security
3. **Encryption**: Encryption in transit for all API calls
4. **Logging**: Structured logging without sensitive data exposure

## Performance Considerations

### Optimization Strategies

1. **Connection Reuse**: HTTP session pooling for multiple requests
2. **Response Caching**: Cache frequently requested patent data (optional)
3. **Batch Processing**: Optimize multiple USPTO queries in sequence
4. **Timeout Configuration**: 30-second timeout for USPTO API calls

### Scalability

1. **Lambda Concurrency**: Shared concurrency with other database tools
2. **Memory Allocation**: 1024 MB (same as current Database Gateway)
3. **Cold Start Optimization**: Minimize dependencies and initialization time
4. **Rate Limit Handling**: Queue requests if approaching USPTO API limits

## Deployment Configuration

### Lambda Configuration Updates

```python
LAMBDA_CONFIG = {
    "runtime": "python3.11",
    "memory": 1024,  # MB (unchanged)
    "timeout": 300,  # seconds (5 minutes, unchanged)
    "environment_variables": {
        "LOG_LEVEL": "INFO",
        "USPTO_API_BASE_URL": "https://api.uspto.gov/api/v1/patent/applications/search",
        "USPTO_API_KEY": "${USPTO_API_KEY}",  # From Secrets Manager or env
        "REQUEST_TIMEOUT": "30",
        "MAX_RETRIES": "3"
    }
}
```

### CDK Stack Updates

```typescript
// Update Database Gateway Lambda environment
this.lambdaFunction.addEnvironment('USPTO_API_BASE_URL', 
    'https://api.uspto.gov/api/v1/patent/applications/search');

// Add USPTO API key from Secrets Manager (optional)
const usptoApiKey = secretsmanager.Secret.fromSecretNameV2(
    this, 'USPTOApiKey', 'uspto-api-key'
);
usptoApiKey.grantRead(this.lambdaFunction);

// Update tool schema to include USPTO tools
const toolSchema = agentcore.ToolSchema.fromLocalAsset(
    path.join(__dirname, "tool-schema.json")  // Now includes USPTO tools
);

// Update SSM parameter with new tool count
this.configParameter = new ssm.StringParameter(this, "GatewayConfig", {
    parameterName: "/gateways/database-gateway",
    stringValue: Fn.sub(
        JSON.stringify({
            gateway_id: "${GatewayId}",
            gateway_url: "${GatewayUrl}",
            tools_count: 35,  // Updated from 34 to 35 (added 1 USPTO tool)
            description: "Database Gateway with comprehensive biomedical database access including USPTO patents",
        }),
        { /* ... */ }
    ),
});
```

### Requirements.txt Updates

```txt
# Existing dependencies
requests>=2.31.0
boto3>=1.28.0
botocore>=1.31.0

# No new dependencies needed - USPTO client uses existing requests library
```

## Monitoring and Observability

### CloudWatch Metrics

1. **Request Metrics**: 
   - USPTO query count by tool type
   - Success rate for USPTO queries
   - Error rate by error category

2. **Performance Metrics**:
   - USPTO API response time
   - Lambda execution time for USPTO queries
   - Rate limiting events

3. **Business Metrics**:
   - Most searched drugs/assignees/inventors
   - Patent search trends over time
   - Technology area distribution

### Logging Strategy

```python
LOGGING_CONFIG = {
    "level": "INFO",
    "format": "structured_json",
    "fields": [
        "timestamp", "request_id", "tool_name", "parameters",
        "response_time", "success", "error_type", "result_count"
    ]
}

# Example log entry
{
    "timestamp": "2025-01-09T10:30:00Z",
    "request_id": "abc-123",
    "tool_name": "query_uspto_by_drug",
    "parameters": {"drug_name": "aspirin", "limit": 25},
    "response_time": 1.2,
    "success": true,
    "result_count": 15
}
```

### Alerting

1. **Error Rate Alerts**: Alert when USPTO error rate exceeds 10%
2. **Performance Alerts**: Alert when USPTO response time exceeds 30 seconds
3. **API Limit Alerts**: Alert when approaching USPTO API rate limits
4. **Integration Health**: Monitor successful integration with other database tools

## Migration Strategy

### Phase 1: Code Migration (Week 1)

1. Copy USPTO client code to `gateways/database/function/uspto_client.py`
2. Add USPTO query functions to `gateways/database/function/database.py`
3. Update Lambda handler routing in `lambda_function.py`
4. Add USPTO tools to `tool-schema.json`

### Phase 2: Testing (Week 1-2)

1. Write unit tests for USPTO client and query functions
2. Write integration tests for Lambda handler routing
3. Test USPTO queries alongside other database queries
4. Verify error handling and response formats

### Phase 3: Infrastructure Updates (Week 2)

1. Update CDK stack with USPTO environment variables
2. Deploy updated Database Gateway Lambda
3. Verify tool schema includes USPTO tools
4. Test AgentCore Gateway integration

### Phase 4: Agent Migration (Week 2-3)

1. Update agents to use Database Gateway for USPTO queries
2. Test agent workflows with integrated USPTO tools
3. Monitor for any issues or regressions
4. Gather feedback from users

### Phase 5: Deprecation (Week 3-4)

1. Mark standalone USPTO Lambda as deprecated
2. Update documentation to reflect unified gateway
3. Remove standalone USPTO infrastructure
4. Archive standalone USPTO code for reference

## Rollback Plan

If issues are discovered during migration:

1. **Immediate Rollback**: Revert CDK stack to previous version
2. **Agent Rollback**: Update agents to use standalone USPTO tool
3. **Investigation**: Analyze logs and metrics to identify root cause
4. **Fix and Retry**: Address issues and retry migration

## Success Criteria

The integration is considered successful when:

1. All USPTO search functionality works through Database Gateway
2. Response formats match other database tools
3. Error handling is consistent across all tools
4. Performance is equivalent to standalone tool
5. All tests pass (unit and integration)
6. Agents successfully use integrated USPTO tools
7. No increase in error rates or latency
8. Standalone USPTO infrastructure is removed

## Integration Points

### USPTO API

- Base URL: `https://api.uspto.gov/api/v1/patent/applications/search`
- Authentication: API key in X-API-KEY header
- Rate Limits: Respect USPTO API guidelines
- Response Format: JSON

### Database Gateway

- Consistent tool naming: `query_uspto_*`
- Standard response format with success, data, metadata
- Error handling following gateway patterns
- Logging and monitoring integration

### AgentCore Gateway

- Tool registration through CDK stack
- Lambda target configuration with updated tool schema
- Request/response format following AgentCore standards
- Compatible with multi-agent workflows

### Platform Integration

- Consistent with other biomedical tools (FDA, PubMed, ChEMBL, STRING)
- Shared utility functions for common operations
- Standard logging and monitoring patterns
- Compatible with unified research agent workflows
