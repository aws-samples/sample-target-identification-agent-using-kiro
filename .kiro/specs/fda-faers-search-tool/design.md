# FDA FAERS Search Tool - Design Document

## Overview

The FDA FAERS Search Tool provides pharmaceutical research agents with comprehensive access to FDA Adverse Event Reporting System data through a serverless, scalable architecture built on AWS services. The design follows the proven blueprint of the existing FDA Drug Search Tool while optimizing for the unique characteristics of FAERS quarterly data files.

## Architecture

### High-Level Architecture

```mermaid
graph TB
    A[AI Agents] --> B[AgentCore Gateway]
    B --> C[FAERS Lambda Function]
    C --> D[Amazon Athena]
    D --> E[AWS Glue Data Catalog]
    D --> F[S3 FAERS Data Bucket]
    G[Manual Data Upload] --> F
    H[Glue ETL Jobs] --> F
    H --> E
    I[CloudWatch Logs] --> C
    J[IAM Roles] --> C
    J --> D
```

### Data Flow Architecture

```mermaid
sequenceDiagram
    participant Agent as AI Agent
    participant Gateway as AgentCore Gateway
    participant Lambda as FAERS Lambda
    participant Athena as Amazon Athena
    participant S3 as S3 Data Bucket
    participant Glue as Glue Catalog

    Agent->>Gateway: Tool Request (search_adverse_events_by_drug)
    Gateway->>Lambda: Invoke with parameters
    Lambda->>Glue: Get table schema
    Lambda->>Athena: Execute SQL query
    Athena->>S3: Scan partitioned data
    S3-->>Athena: Return query results
    Athena-->>Lambda: Query response
    Lambda->>Lambda: Process & structure results
    Lambda-->>Gateway: Formatted response
    Gateway-->>Agent: Tool response with insights
```

## Components and Interfaces

### 1. Data Storage Layer

#### S3 Bucket Structure

```
faers-data-bucket/
├── raw/                          # Original FDA files
│   ├── year=2024/
│   │   ├── quarter=Q1/
│   │   │   ├── DEMO24Q1.txt     # Demographics
│   │   │   ├── DRUG24Q1.txt     # Drug information
│   │   │   ├── REAC24Q1.txt     # Reactions/adverse events
│   │   │   ├── OUTC24Q1.txt     # Outcomes
│   │   │   ├── RPSR24Q1.txt     # Report sources
│   │   │   ├── THER24Q1.txt     # Therapy dates
│   │   │   └── INDI24Q1.txt     # Indications
│   │   └── quarter=Q2/
│   └── year=2023/
└── processed/                    # Parquet format for queries
    ├── demo/
    │   ├── year=2024/quarter=Q1/
    │   └── year=2024/quarter=Q2/
    ├── drug/
    ├── reac/
    ├── outc/
    ├── rpsr/
    ├── ther/
    └── indi/
```

#### Glue Data Catalog Schema

**Demographics Table (demo)**

```sql
CREATE EXTERNAL TABLE faers_demo (
    primaryid string,
    caseid string,
    caseversion string,
    i_f_code string,
    event_dt string,
    mfr_dt string,
    init_fda_dt string,
    fda_dt string,
    rept_cod string,
    auth_num string,
    mfr_num string,
    mfr_sndr string,
    lit_ref string,
    age string,
    age_cod string,
    age_grp string,
    sex string,
    e_sub string,
    wt string,
    wt_cod string,
    rept_dt string,
    to_mfr string,
    occp_cod string,
    reporter_country string,
    occr_country string
)
PARTITIONED BY (year string, quarter string)
STORED AS PARQUET
```

**Drug Table (drug)**

```sql
CREATE EXTERNAL TABLE faers_drug (
    primaryid string,
    caseid string,
    drug_seq string,
    role_cod string,
    drugname string,
    prod_ai string,
    val_vbm string,
    route string,
    dose_vbm string,
    cum_dose_chr string,
    cum_dose_unit string,
    dechal string,
    rechal string,
    lot_num string,
    exp_dt string,
    nda_num string,
    dose_amt string,
    dose_unit string,
    dose_form string,
    dose_freq string
)
PARTITIONED BY (year string, quarter string)
STORED AS PARQUET
```

**Reactions Table (reac)**

```sql
CREATE EXTERNAL TABLE faers_reac (
    primaryid string,
    caseid string,
    pt string,
    drug_rec_act string
)
PARTITIONED BY (year string, quarter string)
STORED AS PARQUET
```

### 2. Query Processing Layer

#### FAERS Lambda Function Architecture

```python
class FAERSSearchTool:
    """Main FAERS search tool class"""

    def __init__(self):
        self.athena_client = boto3.client('athena')
        self.s3_client = boto3.client('s3')
        self.glue_client = boto3.client('glue')
        self.workgroup = 'faers-queries'
        self.database = 'faers_database'
        self.output_location = 's3://faers-query-results/'

    # Core search methods
    def search_adverse_events_by_drug(self, drug_name: str, **kwargs) -> Dict
    def get_drug_safety_profile(self, drug_name: str, **kwargs) -> Dict
    def search_patient_risk_factors(self, filters: Dict, **kwargs) -> Dict
    def compare_drug_safety_profiles(self, drug_names: List[str], **kwargs) -> Dict
    def get_adverse_event_timeline(self, drug_name: str, **kwargs) -> Dict
```

#### Query Builder Interface

```python
class FAERSQueryBuilder:
    """Builds optimized Athena SQL queries for FAERS data"""

    def build_drug_adverse_events_query(self, drug_name: str, filters: Dict) -> str:
        """
        Builds query joining drug, reac, demo, and outc tables
        Optimizes with partition pruning and column selection
        """
        return f"""
        SELECT
            d.drugname,
            d.prod_ai,
            r.pt as adverse_event,
            demo.age_grp,
            demo.sex,
            demo.reporter_country,
            o.outc_cod as outcome,
            COUNT(*) as event_count
        FROM faers_drug d
        JOIN faers_reac r ON d.primaryid = r.primaryid
        JOIN faers_demo demo ON d.primaryid = demo.primaryid
        LEFT JOIN faers_outc o ON d.primaryid = o.primaryid
        WHERE LOWER(d.drugname) LIKE '%{drug_name.lower()}%'
            OR LOWER(d.prod_ai) LIKE '%{drug_name.lower()}%'
            {self._build_filter_conditions(filters)}
        GROUP BY d.drugname, d.prod_ai, r.pt, demo.age_grp, demo.sex, demo.reporter_country, o.outc_cod
        ORDER BY event_count DESC
        LIMIT {filters.get('limit', 100)}
        """

    def build_safety_profile_query(self, drug_name: str) -> str:
        """Builds comprehensive safety profile analysis query"""

    def build_risk_factor_query(self, filters: Dict) -> str:
        """Builds patient risk factor analysis query"""
```

### 3. AgentCore Gateway Integration

#### Tool Definitions

```python
FAERS_TOOLS = [
    {
        "name": "search_adverse_events_by_drug",
        "description": "Search for adverse events associated with a specific drug",
        "parameters": {
            "drug_name": {"type": "string", "required": True},
            "date_range": {"type": "object", "properties": {"start": "string", "end": "string"}},
            "severity_filter": {"type": "string", "enum": ["all", "serious", "fatal"]},
            "age_group": {"type": "string", "enum": ["all", "pediatric", "adult", "elderly"]},
            "limit": {"type": "integer", "default": 50, "maximum": 200}
        }
    },
    {
        "name": "get_drug_safety_profile",
        "description": "Get comprehensive safety profile analysis for a drug",
        "parameters": {
            "drug_name": {"type": "string", "required": True},
            "comparison_period": {"type": "string", "enum": ["1year", "2years", "5years", "all"]},
            "include_demographics": {"type": "boolean", "default": True}
        }
    },
    {
        "name": "search_patient_risk_factors",
        "description": "Analyze patient populations at risk for adverse events",
        "parameters": {
            "drug_name": {"type": "string"},
            "adverse_event": {"type": "string"},
            "demographic_filters": {"type": "object"},
            "limit": {"type": "integer", "default": 100}
        }
    },
    {
        "name": "compare_drug_safety_profiles",
        "description": "Compare safety profiles between multiple drugs",
        "parameters": {
            "drug_names": {"type": "array", "items": {"type": "string"}, "minItems": 2, "maxItems": 5},
            "comparison_metrics": {"type": "array", "items": {"type": "string"}},
            "time_period": {"type": "string"}
        }
    },
    {
        "name": "get_adverse_event_timeline",
        "description": "Get temporal trends for adverse events associated with a drug",
        "parameters": {
            "drug_name": {"type": "string", "required": True},
            "time_granularity": {"type": "string", "enum": ["quarter", "year"], "default": "quarter"},
            "event_types": {"type": "array", "items": {"type": "string"}}
        }
    }
]
```

## Data Models

### Core Data Structures

```python
@dataclass
class AdverseEvent:
    """Represents a single adverse event record"""
    primary_id: str
    case_id: str
    drug_name: str
    active_ingredient: str
    adverse_event_term: str
    patient_age_group: str
    patient_sex: str
    outcome: str
    reporter_country: str
    report_date: str
    severity: str

@dataclass
class DrugSafetyProfile:
    """Comprehensive safety profile for a drug"""
    drug_name: str
    active_ingredients: List[str]
    total_reports: int
    adverse_events: List[Dict[str, Any]]
    patient_demographics: Dict[str, Any]
    outcomes_distribution: Dict[str, int]
    temporal_trends: List[Dict[str, Any]]
    risk_factors: List[Dict[str, Any]]

@dataclass
class PatientRiskAnalysis:
    """Patient risk factor analysis results"""
    risk_factors: List[Dict[str, Any]]
    demographic_breakdown: Dict[str, Any]
    relative_risks: Dict[str, float]
    high_risk_populations: List[str]
    recommendations: List[str]

@dataclass
class FAERSSearchResult:
    """Standard response format for all FAERS tools"""
    success: bool
    tool_name: str
    query_parameters: Dict[str, Any]
    total_results: int
    results: List[Any]
    agent_summary: Dict[str, Any]
    insights: List[str]
    recommendations: List[str]
    timestamp: str
    query_performance: Dict[str, Any]
```

### Response Processing

```python
class FAERSResponseProcessor:
    """Processes raw Athena results into agent-friendly formats"""

    def process_adverse_events_response(self, raw_results: List[Dict]) -> FAERSSearchResult:
        """Process adverse events search results"""

    def generate_safety_profile_insights(self, safety_data: Dict) -> List[str]:
        """Generate actionable insights from safety profile data"""

    def calculate_risk_metrics(self, event_data: List[Dict]) -> Dict[str, float]:
        """Calculate relative risk and other safety metrics"""

    def create_agent_summary(self, results: Any, tool_name: str) -> Dict[str, Any]:
        """Create structured summary for agent consumption"""
```

## Error Handling

### Error Categories and Responses

```python
class FAERSErrorHandler:
    """Comprehensive error handling for FAERS queries"""

    ERROR_RESPONSES = {
        'DRUG_NOT_FOUND': {
            'message': 'No adverse events found for the specified drug',
            'suggestions': ['Check drug name spelling', 'Try generic name instead of brand name', 'Search for active ingredient'],
            'alternative_searches': []
        },
        'QUERY_TIMEOUT': {
            'message': 'Query took too long to execute',
            'suggestions': ['Reduce date range', 'Add more specific filters', 'Try smaller result limit'],
            'retry_strategy': 'exponential_backoff'
        },
        'INVALID_PARAMETERS': {
            'message': 'Invalid search parameters provided',
            'suggestions': ['Check parameter format', 'Verify date ranges', 'Ensure required fields are provided'],
            'validation_errors': []
        }
    }

    def handle_athena_error(self, error: Exception) -> Dict[str, Any]:
        """Handle Athena-specific errors with appropriate responses"""

    def suggest_alternative_searches(self, drug_name: str) -> List[str]:
        """Suggest alternative drug names when no results found"""
```

## Testing Strategy

### Unit Testing

```python
class TestFAERSSearchTool:
    """Comprehensive unit tests for FAERS search functionality"""

    def test_search_adverse_events_by_drug(self):
        """Test adverse events search with various parameters"""

    def test_drug_safety_profile_generation(self):
        """Test safety profile analysis and insights"""

    def test_patient_risk_factor_analysis(self):
        """Test risk factor identification and calculation"""

    def test_query_builder_optimization(self):
        """Test SQL query generation and optimization"""

    def test_error_handling_scenarios(self):
        """Test various error conditions and responses"""
```

### Integration Testing

```python
class TestFAERSIntegration:
    """End-to-end integration tests"""

    def test_agentcore_gateway_integration(self):
        """Test full AgentCore Gateway workflow"""

    def test_athena_query_execution(self):
        """Test actual Athena queries against sample data"""

    def test_performance_benchmarks(self):
        """Test query performance and response times"""
```

### Sample Data for Testing

```python
SAMPLE_FAERS_DATA = {
    'demo': [
        {
            'primaryid': '12345',
            'age_grp': 'Adult',
            'sex': 'F',
            'reporter_country': 'US',
            'rept_dt': '20240315'
        }
    ],
    'drug': [
        {
            'primaryid': '12345',
            'drugname': 'HERCEPTIN',
            'prod_ai': 'TRASTUZUMAB',
            'role_cod': 'PS'
        }
    ],
    'reac': [
        {
            'primaryid': '12345',
            'pt': 'Cardiomyopathy'
        }
    ]
}
```

## Performance Optimization

### Query Optimization Strategies

1. **Partition Pruning**: Always include year/quarter filters
2. **Column Selection**: Only select required columns
3. **Join Optimization**: Use appropriate join types and order
4. **Result Caching**: Cache frequent queries in Lambda memory
5. **Parallel Processing**: Use Athena's parallel query capabilities

### Cost Optimization

```python
class FAERSCostOptimizer:
    """Optimize Athena query costs"""

    def estimate_query_cost(self, sql_query: str) -> float:
        """Estimate data scan cost before execution"""

    def optimize_query_for_cost(self, sql_query: str) -> str:
        """Rewrite query to minimize data scanned"""

    def implement_result_caching(self, query_hash: str, results: Any) -> None:
        """Cache results to avoid repeated queries"""
```

## Security Implementation

### IAM Roles and Policies

```json
{
    "Version": "2012-10-17",
    "Statement": [
        {
            "Effect": "Allow",
            "Action": [
                "athena:StartQueryExecution",
                "athena:GetQueryExecution",
                "athena:GetQueryResults",
                "athena:StopQueryExecution"
            ],
            "Resource": "arn:aws:athena:*:*:workgroup/faers-queries"
        },
        {
            "Effect": "Allow",
            "Action": ["s3:GetObject", "s3:ListBucket"],
            "Resource": ["arn:aws:s3:::faers-data-bucket/*", "arn:aws:s3:::faers-query-results/*"]
        },
        {
            "Effect": "Allow",
            "Action": ["glue:GetTable", "glue:GetPartitions", "glue:GetDatabase"],
            "Resource": "arn:aws:glue:*:*:catalog/faers_database/*"
        }
    ]
}
```

### Data Encryption

- **At Rest**: S3 server-side encryption with KMS
- **In Transit**: TLS 1.2 for all API communications
- **Query Results**: Encrypted S3 storage for Athena results

## Monitoring and Observability

### CloudWatch Metrics

```python
CUSTOM_METRICS = [
    'FAERSQueryExecutionTime',
    'FAERSQueryCost',
    'FAERSResultCount',
    'FAERSErrorRate',
    'FAERSCacheHitRate'
]

class FAERSMetrics:
    """Custom CloudWatch metrics for FAERS tool"""

    def record_query_performance(self, execution_time: float, cost: float):
        """Record query performance metrics"""

    def record_usage_patterns(self, tool_name: str, parameters: Dict):
        """Track tool usage patterns"""
```

### Logging Strategy

```python
import structlog

logger = structlog.get_logger()

def log_query_execution(drug_name: str, query_type: str, execution_time: float):
    """Structured logging for query execution"""
    logger.info(
        "faers_query_executed",
        drug_name=drug_name,
        query_type=query_type,
        execution_time=execution_time,
        timestamp=datetime.utcnow().isoformat()
    )
```

This design provides a robust, scalable foundation for the FDA FAERS Search Tool that follows your existing architectural patterns while optimizing for the unique requirements of adverse event data analysis.
