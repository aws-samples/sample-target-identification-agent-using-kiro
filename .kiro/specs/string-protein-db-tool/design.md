# Design Document

## Overview

The STRING Protein Database Tool is a Python-based AWS Lambda function that provides access to the STRING protein interaction database through REST API calls. The tool integrates with AWS Bedrock AgentCore Gateway to enable AI agents to query protein-protein interactions, functional associations, and network analysis data. The design follows the established patterns used by other biomedical tools in the platform, particularly the FDA drug search tool structure.

## Architecture

### High-Level Architecture

```
AI Agents → AWS Bedrock AgentCore Gateway → AWS Lambda (STRING Tool) → STRING Database API
```

### Component Structure

```
lib/stacks/backend/agentcore-tools/string-protein-db/
├── index.py                    # Main Lambda handler and STRING API client
├── requirements.txt            # Python dependencies
├── tool-schema.json           # Tool definitions for AgentCore
├── test_agentcore_tool.py     # Unit and integration tests
└── gateway-setup/             # AgentCore Gateway configuration
    ├── lambda_handler.py      # Custom resource handler
    ├── setup_gateway.py       # Gateway setup script
    ├── tools-list.json        # Tool schema for gateway
    ├── test-gateway-secure.py # Gateway testing
    ├── verify_deployment.py   # Deployment verification
    └── README.md              # Setup documentation
```

## Components and Interfaces

### 1. STRING API Client Class

```python
class StringProteinDBTool:
    """STRING Protein Database Tool for AgentCore Gateway"""
    
    def __init__(self):
        self.base_url = "https://string-db.org/api"
        self.session = requests.Session()
        # Configure retry strategy and rate limiting
    
    def search_protein_interactions(self, proteins: List[str], species: int = 9606, limit: int = 10) -> Dict[str, Any]
    def get_functional_enrichment(self, proteins: List[str], species: int = 9606) -> Dict[str, Any]
    def get_network_data(self, proteins: List[str], species: int = 9606, network_type: str = "functional") -> Dict[str, Any]
    def get_protein_annotations(self, proteins: List[str], species: int = 9606) -> Dict[str, Any]
    def resolve_protein_identifiers(self, identifiers: List[str], species: int = 9606) -> Dict[str, Any]
```

### 2. Tool Functions

Based on the STRING database API capabilities and the reference MCP server, the tool will provide these functions:

1. **search_protein_interactions**: Query protein-protein interactions
2. **get_functional_enrichment**: Perform GO/KEGG enrichment analysis
3. **get_network_data**: Retrieve network topology and interaction data
4. **get_protein_annotations**: Get protein functional annotations
5. **resolve_protein_identifiers**: Map between different identifier types

### 3. AgentCore Gateway Integration

The tool integrates with AgentCore Gateway using the same pattern as the FDA tool:

- Custom CloudFormation resource for gateway lifecycle management
- Lambda target configuration with tool schema
- SSM Parameter Store for gateway information storage
- IAM roles and permissions following established patterns

### 4. Response Format Standardization

All tool responses follow a consistent structure:

```python
{
    "success": bool,
    "data": {...},           # Tool-specific response data
    "metadata": {
        "query_parameters": {...},
        "timestamp": "ISO-8601",
        "api_version": "string",
        "rate_limit_info": {...}
    },
    "error": "string"        # Present only if success=false
}
```

## Data Models

### Core Data Structures

```python
@dataclass
class ProteinInteraction:
    protein_a: str
    protein_b: str
    confidence_score: float
    evidence_types: List[str]
    interaction_type: str

@dataclass
class EnrichmentResult:
    term_id: str
    term_name: str
    category: str  # GO_Biological_Process, KEGG_Pathways, etc.
    p_value: float
    fdr: float
    proteins_in_term: List[str]

@dataclass
class NetworkNode:
    protein_id: str
    protein_name: str
    species: int
    annotations: Dict[str, Any]

@dataclass
class NetworkEdge:
    source: str
    target: str
    confidence: float
    evidence: List[str]
    interaction_type: str

@dataclass
class ProteinAnnotation:
    protein_id: str
    protein_name: str
    description: str
    subcellular_location: List[str]
    domains: List[str]
    go_terms: List[str]
```

### API Response Models

```python
class StringAPIResponse:
    """Base response model for STRING API calls"""
    success: bool
    data: Any
    metadata: Dict[str, Any]
    error: Optional[str] = None

class InteractionResponse(StringAPIResponse):
    data: List[ProteinInteraction]

class EnrichmentResponse(StringAPIResponse):
    data: List[EnrichmentResult]

class NetworkResponse(StringAPIResponse):
    data: Dict[str, Any]  # Contains nodes and edges

class AnnotationResponse(StringAPIResponse):
    data: List[ProteinAnnotation]
```

## Error Handling

### Error Categories

1. **Input Validation Errors**: Invalid protein identifiers, unsupported species
2. **API Communication Errors**: Network timeouts, rate limiting, service unavailable
3. **Data Processing Errors**: Malformed API responses, parsing failures
4. **Authentication Errors**: API key issues (if required)

### Error Response Format

```python
{
    "success": false,
    "error": {
        "code": "INVALID_PROTEIN_ID",
        "message": "Protein identifier 'XYZ123' not found in STRING database",
        "details": {
            "provided_id": "XYZ123",
            "suggestions": ["ABC123", "DEF456"],
            "supported_formats": ["gene_name", "uniprot_id", "ensembl_id"]
        }
    },
    "metadata": {
        "timestamp": "2025-01-09T10:30:00Z",
        "query_parameters": {...}
    }
}
```

### Retry Logic

- Implement exponential backoff for rate-limited requests
- Maximum 3 retry attempts for transient failures
- Circuit breaker pattern for persistent API failures
- Graceful degradation when partial data is available

## Testing Strategy

### Unit Tests

1. **API Client Tests**: Mock STRING API responses and test parsing logic
2. **Data Model Tests**: Validate data structure serialization/deserialization
3. **Error Handling Tests**: Test various error conditions and response formats
4. **Input Validation Tests**: Test parameter validation and sanitization

### Integration Tests

1. **Live API Tests**: Test against actual STRING database (with rate limiting)
2. **AgentCore Gateway Tests**: Test tool invocation through gateway
3. **End-to-End Tests**: Test complete workflow from agent request to response
4. **Performance Tests**: Test response times and throughput limits

### Test Data

```python
# Test protein sets for different scenarios
TEST_PROTEINS = {
    "small_set": ["TP53", "BRCA1", "EGFR"],
    "large_set": ["TP53", "BRCA1", "EGFR", "MYC", "RB1", "PTEN", "APC", "KRAS"],
    "mixed_identifiers": ["TP53", "P04637", "ENSG00000141510"],
    "invalid_set": ["INVALID1", "NOTFOUND2"]
}

# Expected interaction patterns
EXPECTED_INTERACTIONS = {
    ("TP53", "BRCA1"): {"confidence": ">0.7", "evidence": ["experimental", "database"]},
    ("EGFR", "KRAS"): {"confidence": ">0.8", "evidence": ["experimental", "coexpression"]}
}
```

## Security Considerations

### API Security

1. **Rate Limiting**: Implement client-side rate limiting to respect STRING API limits
2. **Input Sanitization**: Validate and sanitize all user inputs
3. **Error Information**: Avoid exposing sensitive system information in error messages
4. **Logging**: Log requests for monitoring while avoiding sensitive data

### AWS Security

1. **IAM Roles**: Minimal permissions following principle of least privilege
2. **VPC Configuration**: Deploy Lambda in VPC if required for network security
3. **Encryption**: Use encryption in transit and at rest for sensitive data
4. **Secrets Management**: Use AWS Secrets Manager for any API keys

## Performance Considerations

### Optimization Strategies

1. **Caching**: Implement response caching for frequently requested data
2. **Batch Processing**: Optimize batch requests to STRING API
3. **Connection Pooling**: Reuse HTTP connections for multiple requests
4. **Response Compression**: Enable gzip compression for large responses

### Scalability

1. **Lambda Concurrency**: Configure appropriate concurrency limits
2. **API Rate Limits**: Implement queuing for high-volume requests
3. **Memory Allocation**: Optimize Lambda memory based on typical workloads
4. **Timeout Configuration**: Set appropriate timeouts for different operation types

## Deployment Configuration

### Lambda Configuration

```python
LAMBDA_CONFIG = {
    "runtime": "python3.11",
    "memory": 512,  # MB
    "timeout": 30,  # seconds
    "environment_variables": {
        "STRING_API_BASE_URL": "https://string-db.org/api",
        "LOG_LEVEL": "INFO",
        "CACHE_TTL": "3600"
    }
}
```

### AgentCore Gateway Configuration

```python
GATEWAY_CONFIG = {
    "name": "string-protein-db-gateway",
    "enable_semantic_search": False,
    "target_type": "lambda",
    "tool_schema_source": "inline"
}
```

## Monitoring and Observability

### CloudWatch Metrics

1. **Request Metrics**: Request count, success rate, error rate
2. **Performance Metrics**: Response time, API latency, cache hit rate
3. **Business Metrics**: Protein queries per day, most requested proteins
4. **Error Metrics**: Error types, rate limiting events, timeout occurrences

### Logging Strategy

```python
LOGGING_CONFIG = {
    "level": "INFO",
    "format": "structured_json",
    "fields": [
        "timestamp", "request_id", "tool_name", "parameters",
        "response_time", "success", "error_type"
    ]
}
```

### Alerting

1. **Error Rate Alerts**: Alert when error rate exceeds 5%
2. **Performance Alerts**: Alert when response time exceeds 10 seconds
3. **API Limit Alerts**: Alert when approaching STRING API rate limits
4. **Gateway Health**: Monitor AgentCore Gateway connectivity

## Integration Points

### STRING Database API

- Base URL: `https://string-db.org/api`
- Authentication: Public API (no key required for basic usage)
- Rate Limits: Respect API guidelines (typically 1 request per second)
- Response Format: JSON or TSV (prefer JSON for structured parsing)

### AgentCore Gateway

- Tool registration through CloudFormation custom resource
- Lambda target configuration with inline tool schema
- Request/response format following AgentCore standards
- Error handling compatible with agent expectations

### Platform Integration

- Consistent with other biomedical tools (FDA, PubMed, etc.)
- Shared utility functions for common operations
- Standard logging and monitoring patterns
- Compatible with multi-agent workflows