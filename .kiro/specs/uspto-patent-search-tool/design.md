# USPTO Patent Search Tool Design Document

## Overview

The USPTO Patent Search Tool is designed as a comprehensive patent intelligence system that integrates with the US Patent and Trademark Office's Open Data Portal API. Following the established patterns of the FDA FAERS, PubMed, and FDA Drug Search tools, this tool provides AI agents with structured patent data for drug discovery workflows, competitive intelligence, and intellectual property analysis.

The tool implements a Lambda-based architecture using AWS CDK, with Python implementation following the modern patterns established in the FAERS tool. It includes sophisticated patent search capabilities, agent-friendly data processing, and comprehensive error handling to support the Target Identification Platform's multi-agent AI workflows through Amazon Bedrock AgentCore Gateway.

## Architecture

### High-Level Architecture

```mermaid
graph TB
    A[AI Agents] --> B[Amazon Bedrock AgentCore Gateway]
    B --> C[USPTO Patent Search Lambda]
    C --> D[USPTO Open Data Portal API]
    C --> E[CloudWatch Logs]
    C --> F[Config Management]

    subgraph "AWS Infrastructure"
        G[VPC] --> C
        H[Security Groups] --> C
        I[IAM Roles] --> C
    end

    subgraph "Patent Data Processing"
        C --> J[Patent Search Engine]
        C --> K[Portfolio Analyzer]
        C --> L[Agent Data Formatter]
    end
```

### Component Architecture

The USPTO tool follows the same architectural patterns as existing tools:

1. **CDK Stack** (`agentcore-uspto-tool.ts`): Infrastructure definition following existing patterns
2. **Lambda Function** (`index.py`): Core patent search and analysis logic
3. **Tool Schema** (`tool-schema.json`): AgentCore tool definitions
4. **Configuration** (`config.json`): API key and configuration management
5. **Testing Suite** (`test_uspto_tool.py`): Comprehensive test coverage

### API Integration Architecture

```mermaid
sequenceDiagram
    participant Agent as AI Agent
    participant Gateway as AgentCore Gateway
    participant Lambda as USPTO Lambda
    participant API as USPTO API
    participant Config as Config Store

    Agent->>Gateway: Patent Search Request
    Gateway->>Lambda: Tool Invocation
    Lambda->>Config: Load API Key
    Lambda->>API: USPTO API Call
    API->>Lambda: Patent Data Response
    Lambda->>Lambda: Process & Analyze Data
    Lambda->>Gateway: Structured Response
    Gateway->>Agent: Patent Intelligence
```

## Components and Interfaces

### 1. CDK Stack Component (`AgentcoreUSPTOTool`)

Following the established pattern from other tools:

```typescript
export class AgentcoreUSPTOTool extends Construct {
    public readonly usptoLambdaFunction: CommonPythonFunction;
    public readonly usptoLambdaArn: string;
    public readonly toolSchemaPath: string;

    constructor(scope: Construct, id: string, props: AgentcoreUSPTOToolProps = {}) {
        // Lambda function configuration
        // Environment variables for USPTO API
        // VPC and security group configuration
        // CloudWatch logging setup
    }
}
```

**Key Features:**

- Consistent naming convention: `agentcore-uspto-patent-tool`
- Environment variables: `USPTO_API_BASE_URL`, `USPTO_API_KEY_PATH`, `LOG_LEVEL`
- Memory: 1024MB (patent data can be large)
- Timeout: 5 minutes (complex searches may take time)
- VPC integration for security

### 2. Patent Search Engine (`USPTOPatentSearchTool`)

Core search functionality with multiple search methods:

```python
class USPTOPatentSearchTool:
    def __init__(self):
        self.config = self._load_config()
        self.base_url = self.config["uspto_api"]["base_url"]
        self.api_key = self.config["uspto_api"]["api_key"]
        self.session = self._configure_session()

    # Search methods
    def search_patents_by_drug_name(self, drug_name: str, limit: int = 10)
    def search_patents_by_inventor(self, inventor_name: str, limit: int = 20)
    def search_patents_by_assignee(self, assignee_name: str, limit: int = 25)
    def search_patents_by_classification(self, classification_codes: List[str], limit: int = 30)
    def search_patents_by_date_range(self, start_date: str, end_date: str, limit: int = 50)
    def get_patent_details(self, patent_number: str)
```

### 3. Patent Data Models

Structured data models for consistent patent information:

```python
@dataclass
class PatentRecord:
    patent_number: str
    title: str
    abstract: str
    inventors: List[str]
    assignees: List[str]
    publication_date: str
    classification_codes: List[str]
    legal_status: str
    citations: PatentCitations
    agent_summary: PatentAgentSummary

@dataclass
class PatentAgentSummary:
    relevance_score: float
    technology_area: str
    competitive_significance: str
    innovation_level: str
    commercial_potential: str
    key_claims: List[str]
```

### 4. Portfolio Analysis Engine

Advanced analytics for patent portfolio intelligence:

```python
class PatentPortfolioAnalyzer:
    def analyze_assignee_portfolio(self, patents: List[PatentRecord])
    def analyze_technology_trends(self, patents: List[PatentRecord])
    def identify_white_space_opportunities(self, patents: List[PatentRecord])
    def assess_competitive_landscape(self, patents: List[PatentRecord])
    def generate_innovation_metrics(self, patents: List[PatentRecord])
```

### 5. Configuration Management

Secure API key management following the established config pattern:

```json
{
    "uspto_api": {
        "base_url": "https://api.uspto.gov",
        "api_key": "naodxkbhcbsmypujpqjszfkowkpsbl",
        "timeout_seconds": 30,
        "max_retries": 3,
        "cache_ttl_seconds": 604800,
        "max_results_per_query": 100
    },
    "logging": {
        "level": "INFO",
        "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    },
    "lambda": {
        "memory_size": 1024,
        "timeout_minutes": 5
    }
}
```

## Data Models

### Patent Search Response Structure

```python
{
    "success": True,
    "search_type": "drug_name",
    "query": "trastuzumab",
    "total_results": 45,
    "returned_results": 10,
    "patents": [
        {
            "patent_number": "US10123456B2",
            "title": "Humanized Anti-HER2 Antibodies",
            "abstract": "Methods and compositions for...",
            "inventors": ["Smith, John", "Doe, Jane"],
            "assignees": ["Genentech, Inc."],
            "publication_date": "2023-03-15",
            "classification_codes": ["A61K39/395", "C07K16/32"],
            "legal_status": "Active",
            "agent_summary": {
                "relevance_score": 9.2,
                "technology_area": "Monoclonal Antibodies",
                "competitive_significance": "High",
                "innovation_level": "Breakthrough",
                "commercial_potential": "High",
                "key_claims": ["Humanized antibody sequences", "Therapeutic methods"]
            }
        }
    ],
    "portfolio_analysis": {
        "technology_distribution": {"Antibodies": 15, "Small Molecules": 8},
        "temporal_trends": {"2020": 5, "2021": 8, "2022": 12, "2023": 20},
        "key_players": ["Genentech", "Roche", "Novartis"],
        "white_space_opportunities": ["Antibody-drug conjugates", "Bispecific antibodies"]
    },
    "timestamp": "2025-01-27T10:30:00Z"
}
```

### Patent Detail Response Structure

```python
{
    "success": True,
    "patent_number": "US10123456B2",
    "basic_info": {
        "title": "Humanized Anti-HER2 Antibodies",
        "abstract": "Full abstract text...",
        "inventors": ["Smith, John", "Doe, Jane"],
        "assignees": ["Genentech, Inc."],
        "publication_date": "2023-03-15",
        "filing_date": "2021-09-10",
        "priority_date": "2020-09-10"
    },
    "legal_info": {
        "status": "Active",
        "expiration_date": "2041-09-10",
        "maintenance_fees_paid": True,
        "patent_family_size": 12
    },
    "technical_info": {
        "classification_codes": {
            "cpc": ["A61K39/395", "C07K16/32"],
            "ipc": ["A61K39/395", "C07K16/32"],
            "uspc": ["424/130.1", "530/387.3"]
        },
        "field_of_search": ["Immunology", "Protein Chemistry"],
        "claims_count": 25
    },
    "citations": {
        "backward_citations": [
            {"patent_number": "US8675309B2", "relevance": "High"},
            {"patent_number": "US7892549B2", "relevance": "Medium"}
        ],
        "forward_citations": [
            {"patent_number": "US11234567B2", "relevance": "High"}
        ],
        "non_patent_literature": [
            {"title": "Nature Biotechnology Article", "year": 2019}
        ]
    },
    "agent_analysis": {
        "competitive_landscape": "Dominant position in HER2 antibody space",
        "innovation_assessment": "Foundational patent with broad claims",
        "commercial_impact": "Blockbuster therapeutic enabling patent",
        "prior_art_strength": "Strong novelty over existing antibodies",
        "freedom_to_operate": "Blocking patent for competitors"
    }
}
```

## Error Handling

### API Error Management

Following established patterns with USPTO-specific error handling:

```python
class USPTOAPIError(Exception):
    """Custom exception for USPTO API errors"""
    pass

def handle_uspto_api_errors(response):
    """Handle USPTO-specific API error responses"""
    if response.status_code == 401:
        raise USPTOAPIError("Invalid API key or authentication failed")
    elif response.status_code == 429:
        raise USPTOAPIError("Rate limit exceeded - implement backoff")
    elif response.status_code == 404:
        raise USPTOAPIError("Patent or endpoint not found")
    elif response.status_code >= 500:
        raise USPTOAPIError("USPTO API server error - retry recommended")
```

### Search Result Validation

```python
def validate_patent_data(patent_data):
    """Validate patent data structure and completeness"""
    required_fields = ['patent_number', 'title', 'inventors', 'assignees']
    for field in required_fields:
        if field not in patent_data or not patent_data[field]:
            logger.warning(f"Missing required field: {field}")

    # Validate patent number format
    if not re.match(r'^US\d{7,8}[A-Z]\d?$', patent_data.get('patent_number', '')):
        logger.warning(f"Invalid patent number format: {patent_data.get('patent_number')}")
```

## Testing Strategy

### Unit Testing Framework

Following the established testing patterns:

```python
class TestUSPTOPatentSearchTool(unittest.TestCase):
    def setUp(self):
        self.tool = USPTOPatentSearchTool()
        self.mock_config = self._load_test_config()

    def test_search_patents_by_drug_name(self):
        """Test drug name search functionality"""
        result = self.tool.search_patents_by_drug_name("trastuzumab", limit=5)
        self.assertTrue(result['success'])
        self.assertIn('patents', result)
        self.assertLessEqual(len(result['patents']), 5)

    def test_search_patents_by_inventor(self):
        """Test inventor search functionality"""
        # Test implementation

    def test_api_error_handling(self):
        """Test API error handling scenarios"""
        # Test implementation

    def test_patent_data_validation(self):
        """Test patent data validation"""
        # Test implementation
```

### Integration Testing

```python
class TestUSPTOIntegration(unittest.TestCase):
    def test_real_api_connection(self):
        """Test actual USPTO API connectivity"""
        # Use test API key for real API calls

    def test_rate_limiting(self):
        """Test rate limiting implementation"""
        # Test rapid successive calls

    def test_large_result_sets(self):
        """Test handling of large patent result sets"""
        # Test with high limits and complex queries
```

### Performance Testing

```python
def test_search_performance():
    """Test search performance benchmarks"""
    start_time = time.time()
    result = tool.search_patents_by_drug_name("aspirin", limit=100)
    execution_time = time.time() - start_time

    assert execution_time < 30  # Should complete within 30 seconds
    assert result['success']
    assert len(result['patents']) <= 100
```

## Security Considerations

### API Key Management

- Store API key in `config.json` file within the Lambda deployment package
- Use environment variables to specify config file path
- Implement key rotation capabilities
- Log API usage without exposing keys

### Data Privacy

- No storage of patent data beyond request lifecycle
- Sanitize logs to remove sensitive information
- Implement request/response size limits
- Follow USPTO terms of service for data usage

### Rate Limiting and Abuse Prevention

```python
class RateLimiter:
    def __init__(self, requests_per_second=10, burst_limit=50):
        self.requests_per_second = requests_per_second
        self.burst_limit = burst_limit
        self.request_times = deque()

    def wait_if_needed(self):
        """Implement rate limiting with burst capability"""
        now = time.time()
        # Remove old requests outside the time window
        while self.request_times and now - self.request_times[0] > 1.0:
            self.request_times.popleft()

        # Check if we need to wait
        if len(self.request_times) >= self.requests_per_second:
            sleep_time = 1.0 - (now - self.request_times[0])
            if sleep_time > 0:
                time.sleep(sleep_time)

        self.request_times.append(now)
```

## Deployment Architecture

### AWS CDK Integration

The tool integrates with the existing backend stack following established patterns:

```typescript
// In lib/stacks/backend/index.ts
import { AgentcoreUSPTOTool } from "./agentcore-uspto-tool";

export class BackendStack extends Stack {
    constructor(scope: Construct, id: string, props: BackendStackProps) {
        // ... existing code ...

        // USPTO Patent Search Tool
        const usptoTool = new AgentcoreUSPTOTool(this, "USPTOTool", {
            vpc: this.vpc,
            securityGroup: this.lambdaSecurityGroup,
        });

        // Register with AgentCore Gateway
        this.agentcoreGateway.addTool(usptoTool.getAgentcoreTargetConfig());
    }
}
```

### Environment Configuration

```typescript
environment: {
    LOG_LEVEL: "INFO",
    USPTO_API_BASE_URL: "https://developer.uspto.gov/api/v1",
    USPTO_CONFIG_PATH: "/opt/config.json",
    REQUEST_TIMEOUT: "30",
    MAX_RETRIES: "3",
    RATE_LIMIT_RPS: "10"
}
```

### Monitoring and Observability

- CloudWatch metrics for API call success/failure rates
- Custom metrics for patent search performance
- Structured logging for debugging and analysis
- Alarms for API quota usage and error rates

This design ensures the USPTO Patent Search Tool integrates seamlessly with the existing Target Identification Platform while providing comprehensive patent intelligence capabilities for AI-driven drug discovery workflows.
