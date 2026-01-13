# Design Document

## Overview

The FDA FAERS Database Gateway Integration consolidates the standalone FDA FAERS Search Tool into the unified Database Gateway Lambda function. This integration enables pharmaceutical researchers to access FDA Adverse Event Reporting System (FAERS) data alongside 35+ other biomedical databases through a single AgentCore Gateway endpoint. The design implements a **single `query_faers` function** that intelligently handles different search types (adverse events, safety profiles, risk factors, comparisons, timelines) based on the parameters provided, following the same pattern as `query_uspto`, `query_pubmed`, and other database tools. This preserves all existing FAERS functionality while eliminating duplicate infrastructure and providing a consistent interface for multi-database drug safety research workflows.

## Architecture

### High-Level Architecture

```
AI Agents → AWS Bedrock AgentCore Gateway → Database Gateway Lambda → OpenFDA FAERS API
                                          ├─→ UniProt API
                                          ├─→ ChEMBL API
                                          ├─→ PubMed API
                                          ├─→ USPTO API
                                          └─→ 30+ other databases
```

### Current State (Before Integration)

```
lib/stacks/backend/
├── agentcore-database-gateway/          # Unified gateway for 35+ databases
│   ├── index.ts                         # CDK stack
│   └── tool-schema.json                 # Tool definitions
├── agentcore-tools/
│   └── fda-faers-search/                # Standalone FAERS Lambda
│       ├── index.py                     # FAERS Lambda handler
│       ├── tool-schema.json             # FAERS tool definitions
│       └── requirements.txt

gateways/database/function/
├── lambda_function.py                   # Database gateway handler
├── database.py                          # 35+ database query functions
└── requirements.txt
```

### Target State (After Integration)

```
lib/stacks/backend/
├── agentcore-database-gateway/          # Unified gateway for ALL databases
│   ├── index.ts                         # CDK stack (updated)
│   └── tool-schema.json                 # Tool definitions (includes FAERS)
└── agentcore-tools/
    └── fda-faers-search/                # DEPRECATED - to be removed
        └── README.md                    # Migration notice

gateways/database/function/
├── lambda_function.py                   # Database gateway handler (updated)
├── database.py                          # 35+ database functions + FAERS
└── requirements.txt                     # Updated dependencies (no changes needed)
```

## Components and Interfaces

### 1. FAERS Query Function (in database.py)

Following the same pattern as other database tools (query_uniprot, query_pubmed, query_uspto, etc.), FAERS will be implemented as a **single function** in `database.py` that intelligently handles different search types based on the parameters provided:

```python
def query_faers(
    prompt: Optional[str] = None,
    drug_name: Optional[str] = None,
    drug_names: Optional[List[str]] = None,
    adverse_event: Optional[str] = None,
    date_range: Optional[Dict[str, str]] = None,
    severity_filter: str = "all",
    age_group: str = "all",
    limit: int = 50,
    comparison_period: str = "2years",
    include_demographics: bool = True,
    time_granularity: str = "quarter",
    event_types: Optional[List[str]] = None
) -> Dict[str, Any]:
    """
    Query FDA FAERS database for adverse event data with flexible search parameters.
    
    Intelligently routes to appropriate FAERS operation based on parameters:
    - Single drug_name → adverse event search
    - Multiple drug_names → comparative safety profile analysis
    - adverse_event specified → patient risk factor analysis
    - time_granularity specified → adverse event timeline analysis
    
    Args:
        prompt: Natural language query (e.g., "Find adverse events for trastuzumab")
        drug_name: Single drug name for adverse event search
        drug_names: List of 2-5 drug names for comparative analysis
        adverse_event: Specific adverse event to filter by
        date_range: Date range filter {"start": "YYYY-MM-DD", "end": "YYYY-MM-DD"}
        severity_filter: Filter by severity ("all", "serious", "fatal")
        age_group: Filter by age group ("all", "pediatric", "adult", "elderly")
        limit: Maximum number of results to return (default: 50, max: 200)
        comparison_period: Time period for comparisons ("1year", "2years", "5years", "all")
        include_demographics: Include demographic breakdown in results
        time_granularity: Time granularity for timeline ("quarter", "year")
        event_types: Specific adverse event types for timeline analysis
    
    Returns:
        Dict containing adverse event data with agent-friendly summaries and insights
    """
    # Implementation follows same pattern as query_pubmed, query_uspto
    # - Determine operation type based on which parameters are provided
    # - Build appropriate OpenFDA API query
    # - Execute search and process results
    # - Format results with safety insights
    # - Return structured response
```


### 2. Implementation Pattern (Following Other Database Tools)

The FAERS function will follow the exact same pattern as `query_pubmed`, `query_uspto`, and other database tools:

```python
def query_faers(
    prompt: Optional[str] = None,
    drug_name: Optional[str] = None,
    drug_names: Optional[List[str]] = None,
    adverse_event: Optional[str] = None,
    date_range: Optional[Dict[str, str]] = None,
    severity_filter: str = "all",
    age_group: str = "all",
    limit: int = 50,
    comparison_period: str = "2years",
    include_demographics: bool = True,
    time_granularity: str = "quarter",
    event_types: Optional[List[str]] = None
) -> Dict[str, Any]:
    """Query FDA FAERS database for adverse event data"""
    
    # OpenFDA FAERS API configuration
    base_url = "https://api.fda.gov/drug/event.json"
    
    # Determine operation type based on parameters
    operation_type = None
    search_params = {}
    
    if prompt and not drug_name and not drug_names:
        # Natural language query - treat as single drug search
        operation_type = "adverse_events"
        drug_name = prompt
    
    # Intelligent routing based on parameters
    if drug_names and len(drug_names) >= 2:
        # Multiple drugs → comparative safety profile
        operation_type = "compare_safety_profiles"
        return _compare_drug_safety_profiles(
            drug_names, comparison_period, include_demographics, limit
        )
    elif adverse_event:
        # Adverse event specified → patient risk factors
        operation_type = "patient_risk_factors"
        return _search_patient_risk_factors(
            adverse_event, drug_name, age_group, severity_filter, limit
        )
    elif time_granularity or event_types:
        # Timeline parameters → adverse event timeline
        operation_type = "adverse_event_timeline"
        return _get_adverse_event_timeline(
            drug_name, time_granularity, event_types, date_range, limit
        )
    elif drug_name:
        # Single drug → adverse events or safety profile
        if include_demographics:
            operation_type = "safety_profile"
            return _get_drug_safety_profile(
                drug_name, comparison_period, include_demographics, 
                severity_filter, age_group, limit
            )
        else:
            operation_type = "adverse_events"
            return _search_adverse_events_by_drug(
                drug_name, date_range, severity_filter, age_group, limit
            )
    else:
        return {
            "success": False,
            "error": "At least one search parameter must be provided",
            "supported_parameters": [
                "prompt", "drug_name", "drug_names", "adverse_event", 
                "time_granularity", "event_types"
            ]
        }


def _search_adverse_events_by_drug(
    drug_name: str,
    date_range: Optional[Dict[str, str]],
    severity_filter: str,
    age_group: str,
    limit: int
) -> Dict[str, Any]:
    """Search for adverse events associated with a specific drug"""
    base_url = "https://api.fda.gov/drug/event.json"
    
    # Build OpenFDA search query
    search_query = f'patient.drug.medicinalproduct:"{drug_name}"'
    
    # Add severity filter
    if severity_filter == "serious":
        search_query += ' AND serious:1'
    elif severity_filter == "fatal":
        search_query += ' AND seriousnessdeath:1'
    
    # Add age group filter
    if age_group == "pediatric":
        search_query += ' AND patient.patientonsetage:[0+TO+18]'
    elif age_group == "adult":
        search_query += ' AND patient.patientonsetage:[18+TO+65]'
    elif age_group == "elderly":
        search_query += ' AND patient.patientonsetage:[65+TO+120]'
    
    # Add date range filter
    if date_range:
        start_date = date_range.get("start", "").replace("-", "")
        end_date = date_range.get("end", "").replace("-", "")
        if start_date and end_date:
            search_query += f' AND receivedate:[{start_date}+TO+{end_date}]'
    
    # Enforce max limit
    limit = min(limit, 200)
    
    try:
        # Execute OpenFDA API request
        params = {
            "search": search_query,
            "limit": limit
        }
        
        response = requests.get(base_url, params=params, timeout=30)
        response.raise_for_status()
        results = response.json()
        
        # Process and format results
        return _format_adverse_event_results(results, drug_name, "adverse_events")
        
    except requests.exceptions.HTTPError as e:
        if e.response.status_code == 404:
            return {
                "success": False,
                "message": f"No adverse events found for drug: {drug_name}",
                "drug_name": drug_name,
                "search_query": search_query
            }
        return {
            "success": False,
            "error": f"OpenFDA API error: {e.response.status_code}",
            "details": str(e)
        }
    except Exception as e:
        return {
            "success": False,
            "error": f"FAERS search failed: {str(e)}",
            "drug_name": drug_name
        }


def _get_drug_safety_profile(
    drug_name: str,
    comparison_period: str,
    include_demographics: bool,
    severity_filter: str,
    age_group: str,
    limit: int
) -> Dict[str, Any]:
    """Get comprehensive safety profile for a drug"""
    # Get adverse events
    adverse_events = _search_adverse_events_by_drug(
        drug_name, None, severity_filter, age_group, limit
    )
    
    if not adverse_events.get("success"):
        return adverse_events
    
    # Aggregate safety profile data
    safety_profile = {
        "success": True,
        "drug_name": drug_name,
        "operation_type": "safety_profile",
        "total_reports": adverse_events.get("total_results", 0),
        "top_adverse_events": _extract_top_events(adverse_events, 10),
        "severity_distribution": _calculate_severity_distribution(adverse_events),
        "temporal_trends": _analyze_temporal_trends(adverse_events),
        "timestamp": datetime.utcnow().isoformat()
    }
    
    if include_demographics:
        safety_profile["demographics"] = _analyze_demographics(adverse_events)
    
    return safety_profile


def _search_patient_risk_factors(
    adverse_event: str,
    drug_name: Optional[str],
    age_group: str,
    severity_filter: str,
    limit: int
) -> Dict[str, Any]:
    """Search for patient risk factors associated with an adverse event"""
    base_url = "https://api.fda.gov/drug/event.json"
    
    # Build search query
    search_query = f'patient.reaction.reactionmeddrapt:"{adverse_event}"'
    
    if drug_name:
        search_query += f' AND patient.drug.medicinalproduct:"{drug_name}"'
    
    # Add filters
    if severity_filter == "serious":
        search_query += ' AND serious:1'
    elif severity_filter == "fatal":
        search_query += ' AND seriousnessdeath:1'
    
    if age_group != "all":
        age_ranges = {
            "pediatric": "[0+TO+18]",
            "adult": "[18+TO+65]",
            "elderly": "[65+TO+120]"
        }
        search_query += f' AND patient.patientonsetage:{age_ranges[age_group]}'
    
    try:
        params = {
            "search": search_query,
            "limit": min(limit, 200),
            "count": "patient.patientsex"
        }
        
        response = requests.get(base_url, params=params, timeout=30)
        response.raise_for_status()
        results = response.json()
        
        return _format_risk_factor_results(results, adverse_event, drug_name)
        
    except Exception as e:
        return {
            "success": False,
            "error": f"Risk factor search failed: {str(e)}",
            "adverse_event": adverse_event
        }


def _compare_drug_safety_profiles(
    drug_names: List[str],
    comparison_period: str,
    include_demographics: bool,
    limit: int
) -> Dict[str, Any]:
    """Compare safety profiles across multiple drugs"""
    if len(drug_names) < 2 or len(drug_names) > 5:
        return {
            "success": False,
            "error": "Drug comparison requires 2-5 drug names",
            "provided_count": len(drug_names)
        }
    
    # Get safety profiles for each drug
    profiles = {}
    for drug_name in drug_names:
        profile = _get_drug_safety_profile(
            drug_name, comparison_period, include_demographics, "all", "all", limit
        )
        if profile.get("success"):
            profiles[drug_name] = profile
    
    if not profiles:
        return {
            "success": False,
            "error": "No safety data found for any of the specified drugs",
            "drug_names": drug_names
        }
    
    # Generate comparative analysis
    comparison = {
        "success": True,
        "operation_type": "compare_safety_profiles",
        "drug_names": drug_names,
        "comparison_period": comparison_period,
        "profiles": profiles,
        "comparative_analysis": _generate_comparative_analysis(profiles),
        "timestamp": datetime.utcnow().isoformat()
    }
    
    return comparison


def _get_adverse_event_timeline(
    drug_name: str,
    time_granularity: str,
    event_types: Optional[List[str]],
    date_range: Optional[Dict[str, str]],
    limit: int
) -> Dict[str, Any]:
    """Get adverse event timeline for a drug"""
    base_url = "https://api.fda.gov/drug/event.json"
    
    # Build search query
    search_query = f'patient.drug.medicinalproduct:"{drug_name}"'
    
    if event_types:
        event_query = " OR ".join([f'patient.reaction.reactionmeddrapt:"{et}"' for et in event_types])
        search_query += f' AND ({event_query})'
    
    # Determine count field based on granularity
    count_field = "receivedate" if time_granularity == "quarter" else "receivedate"
    
    try:
        params = {
            "search": search_query,
            "count": count_field
        }
        
        response = requests.get(base_url, params=params, timeout=30)
        response.raise_for_status()
        results = response.json()
        
        return _format_timeline_results(results, drug_name, time_granularity)
        
    except Exception as e:
        return {
            "success": False,
            "error": f"Timeline analysis failed: {str(e)}",
            "drug_name": drug_name
        }
```

**Key Simplifications:**
1. **Single function** - just one `query_faers` function in `database.py`
2. **No separate client class** - no `faers_client.py` file needed
3. **Follows established pattern** - same structure as `query_pubmed`, `query_uspto`
4. **Intelligent routing** - determines operation type based on which parameters are provided
5. **Simpler to maintain** - all logic in one place
6. **Uses existing requests library** - no new dependencies


### 3. Lambda Handler Updates (lambda_function.py)

Add FAERS tool routing to the existing handler (single tool, just like query_uspto and query_pubmed):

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
        elif tool_name == 'query_pubmed':
            result = query_pubmed(...)
        elif tool_name == 'query_faers':
            result = query_faers(
                prompt=event.get('prompt'),
                drug_name=event.get('drug_name'),
                drug_names=event.get('drug_names'),
                adverse_event=event.get('adverse_event'),
                date_range=event.get('date_range'),
                severity_filter=event.get('severity_filter', 'all'),
                age_group=event.get('age_group', 'all'),
                limit=event.get('limit', 50),
                comparison_period=event.get('comparison_period', '2years'),
                include_demographics=event.get('include_demographics', True),
                time_granularity=event.get('time_granularity', 'quarter'),
                event_types=event.get('event_types')
            )
        else:
            return {
                'statusCode': 400,
                'body': json.dumps({
                    'error': f'Unknown tool: {tool_name}',
                    'available_tools': [
                        # ... existing tools ...
                        'query_pubmed',
                        'query_faers'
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

Add single FAERS tool definition to the Database Gateway schema:

```json
{
  "name": "query_faers",
  "description": "Query the FDA FAERS (Adverse Event Reporting System) database for drug safety data. Supports searching adverse events by drug, comparing drug safety profiles, analyzing patient risk factors, and generating adverse event timelines. Intelligently routes to appropriate operation based on provided parameters. Returns adverse events with frequencies, severity levels, demographics, and agent-friendly safety insights.",
  "inputSchema": {
    "type": "object",
    "properties": {
      "prompt": {
        "type": "string",
        "description": "Natural language query for FAERS search (e.g., 'Find adverse events for trastuzumab', 'Compare safety of aspirin and ibuprofen')"
      },
      "drug_name": {
        "type": "string",
        "description": "Single drug name for adverse event search or safety profile (e.g., 'trastuzumab', 'aspirin', 'pembrolizumab')"
      },
      "drug_names": {
        "type": "array",
        "items": {"type": "string"},
        "minItems": 2,
        "maxItems": 5,
        "description": "List of 2-5 drug names for comparative safety profile analysis (e.g., ['aspirin', 'ibuprofen', 'naproxen'])"
      },
      "adverse_event": {
        "type": "string",
        "description": "Specific adverse event for patient risk factor analysis (e.g., 'cardiotoxicity', 'hepatotoxicity', 'anaphylaxis')"
      },
      "date_range": {
        "type": "object",
        "properties": {
          "start": {"type": "string", "description": "Start date in YYYY-MM-DD format"},
          "end": {"type": "string", "description": "End date in YYYY-MM-DD format"}
        },
        "description": "Date range filter for adverse events"
      },
      "severity_filter": {
        "type": "string",
        "enum": ["all", "serious", "fatal"],
        "description": "Filter by adverse event severity (default: 'all')"
      },
      "age_group": {
        "type": "string",
        "enum": ["all", "pediatric", "adult", "elderly"],
        "description": "Filter by patient age group (default: 'all')"
      },
      "limit": {
        "type": "integer",
        "minimum": 1,
        "maximum": 200,
        "description": "Maximum number of results to return (default: 50, max: 200)"
      },
      "comparison_period": {
        "type": "string",
        "enum": ["1year", "2years", "5years", "all"],
        "description": "Time period for safety profile comparison (default: '2years')"
      },
      "include_demographics": {
        "type": "boolean",
        "description": "Include demographic breakdown in safety profile (default: true)"
      },
      "time_granularity": {
        "type": "string",
        "enum": ["quarter", "year"],
        "description": "Time granularity for timeline analysis (default: 'quarter')"
      },
      "event_types": {
        "type": "array",
        "items": {"type": "string"},
        "description": "Specific adverse event types to include in timeline analysis"
      }
    },
    "required": []
  }
}
```

## Data Models

### Adverse Event Response

```python
@dataclass
class AdverseEvent:
    report_id: str
    drug_name: str
    adverse_event: str
    severity: str
    patient_age: Optional[int]
    patient_sex: Optional[str]
    report_date: str
    outcome: str

@dataclass
class SafetyProfile:
    drug_name: str
    total_reports: int
    top_adverse_events: List[Dict[str, Any]]
    severity_distribution: Dict[str, int]
    demographic_breakdown: Optional[Dict[str, Any]]
    temporal_trends: Dict[str, Any]

@dataclass
class FAERSSearchResponse:
    success: bool
    operation_type: str
    drug_name: Optional[str]
    total_results: int
    adverse_events: List[AdverseEvent]
    agent_summary: Dict[str, Any]
    timestamp: str
```

## Error Handling

### Error Categories

1. **Input Validation Errors**: Invalid drug names, invalid date ranges, invalid parameter combinations
2. **API Communication Errors**: OpenFDA API timeouts, rate limiting, service unavailable
3. **Data Processing Errors**: Malformed JSON responses, parsing failures
4. **No Results**: Valid query but no matching adverse events found

### Error Response Format

Following the Database Gateway standard:

```python
{
    "success": False,
    "error": "FAERS search failed: Connection timeout",
    "error_category": "CONNECTION_ERROR",
    "suggestions": [
        "Check internet connectivity",
        "Retry the request after a brief delay",
        "Verify OpenFDA service is available"
    ],
    "query_parameters": {"drug_name": "trastuzumab", "limit": 50},
    "timestamp": "2025-01-09T10:30:00Z"
}
```

### Retry Logic

- Exponential backoff for rate-limited requests (429 status)
- Maximum 3 retry attempts for transient failures (500, 502, 503, 504)
- Rate limiting delay of 0.25 seconds between requests
- Circuit breaker pattern for persistent API failures


## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system-essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

### Property 1: FAERS Tool Routing Correctness
*For any* FAERS tool invocation, when the Lambda handler receives the invocation, it should correctly route to the query_faers function and return a successful response.
**Validates: Requirements 1.1, 9.1, 9.2**

### Property 2: Response Format Consistency
*For any* successful database query (FAERS or other databases), the response structure should contain the same top-level keys (success, operation_type, results, timestamp) regardless of which database is queried.
**Validates: Requirements 1.2, 2.4**

### Property 3: Error Isolation
*For any* OpenFDA API failure, other database tools (UniProt, ChEMBL, PubMed, USPTO, etc.) should continue to function normally and return successful responses when queried.
**Validates: Requirements 1.3**

### Property 4: Multi-Database Session Support
*For any* sequence of database queries, FAERS queries should be successfully executable before, after, and interleaved with queries to other databases in the same session.
**Validates: Requirements 1.4**

### Property 5: Functionality Preservation
*For any* FAERS search operation (adverse events, safety profile, risk factors, comparison, timeline), the integrated version should produce equivalent results to the standalone version when given the same inputs.
**Validates: Requirements 2.1, 2.3**

### Property 6: Parameter Naming Consistency
*For any* tool definition in the tool schema, parameter names for common concepts (like result limits, date ranges) should be consistent across all database tools.
**Validates: Requirements 3.3**

### Property 7: Drug Adverse Event Search
*For any* non-empty drug name, the query_faers function should query OpenFDA and either return matching adverse events or return a no-results response with success=false.
**Validates: Requirements 4.1**

### Property 8: Adverse Event Result Completeness
*For any* adverse event returned in search results, it should contain all required fields: event types, frequencies, severity levels, and patient demographics.
**Validates: Requirements 4.2**

### Property 9: Safety Profile Aggregation
*For any* drug safety profile request, the system should aggregate adverse events, demographics, and severity data into a comprehensive profile.
**Validates: Requirements 5.1**

### Property 10: Safety Profile Completeness
*For any* safety profile returned, it should include top adverse events, demographic breakdowns, and temporal trends.
**Validates: Requirements 5.2**

### Property 11: Patient Risk Factor Analysis
*For any* adverse event specified, the system should analyze demographic patterns and return risk factor data.
**Validates: Requirements 6.1**

### Property 12: Comparative Safety Analysis
*For any* list of 2-5 drug names, the system should compare their safety profiles side-by-side and return comparative analysis.
**Validates: Requirements 7.1**

### Property 13: Data Normalization in Comparisons
*For any* drug comparison, the system should normalize data by reporting volume and time period to enable fair comparison.
**Validates: Requirements 7.3**

### Property 14: Adverse Event Timeline Aggregation
*For any* drug with timeline parameters, the system should aggregate adverse events by the specified time period (quarter or year).
**Validates: Requirements 8.1**

### Property 15: Intelligent Operation Routing - Single Drug
*For any* query with a single drug_name parameter, the system should route to adverse event search operation.
**Validates: Requirements 10.1**

### Property 16: Intelligent Operation Routing - Multiple Drugs
*For any* query with multiple drug_names (2-5), the system should route to comparative safety profile analysis.
**Validates: Requirements 10.2**

### Property 17: Intelligent Operation Routing - Risk Factors
*For any* query with adverse_event parameter, the system should route to patient risk factor analysis.
**Validates: Requirements 10.3**

### Property 18: Intelligent Operation Routing - Timeline
*For any* query with time_granularity parameter, the system should route to adverse event timeline analysis.
**Validates: Requirements 10.4**

### Property 19: Exponential Backoff on Rate Limits
*For any* OpenFDA API rate limit response (429), the system should implement exponential backoff and retry the request.
**Validates: Requirements 12.2**

### Property 20: Summary Statistics Presence
*For any* successful FAERS search that returns results, the response should include an agent_summary field containing summary statistics and key safety signals.
**Validates: Requirements 13.1**

### Property 21: Date Range Filtering
*For any* FAERS query with a specified date_range, all returned adverse events should have report dates within that timeframe.
**Validates: Requirements 17.1**

### Property 22: Severity Filtering
*For any* FAERS query with a specified severity_filter, all returned adverse events should match that severity level.
**Validates: Requirements 18.1**

### Property 23: Age Group Filtering
*For any* FAERS query with a specified age_group, all returned adverse events should have patient ages within that age range.
**Validates: Requirements 19.1**

### Property 24: Metadata Completeness
*For any* adverse event results returned, the response should include report counts and data completeness metrics.
**Validates: Requirements 20.1**


## Testing Strategy

### Unit Tests

Test files to be created in `gateways/database/function/`:

1. **test_database_faers.py**: Test database module FAERS functions
   - Test query_faers with various parameter combinations
   - Test intelligent routing logic (single drug, multiple drugs, adverse event, timeline)
   - Test _search_adverse_events_by_drug with filters
   - Test _get_drug_safety_profile with demographics
   - Test _search_patient_risk_factors with age/severity filters
   - Test _compare_drug_safety_profiles with 2-5 drugs
   - Test _get_adverse_event_timeline with different granularities
   - Test input validation and error handling
   - Test severity filtering logic
   - Test age group filtering logic
   - Test date range filtering logic

2. **test_lambda_faers_routing.py**: Test Lambda handler routing
   - Test tool name extraction and routing to query_faers
   - Test parameter passing to FAERS function
   - Test response formatting
   - Test error handling in handler

### Property-Based Tests

Using the property-based testing library specified for the target language (e.g., Hypothesis for Python):

1. **Property 1: FAERS Tool Routing Correctness**
   - Generate random FAERS tool invocations
   - Verify correct routing to query_faers
   - **Feature: fda-faers-database-gateway-integration, Property 1: FAERS Tool Routing Correctness**

2. **Property 2: Response Format Consistency**
   - Generate random database queries (FAERS and others)
   - Verify response structures have consistent top-level keys
   - **Feature: fda-faers-database-gateway-integration, Property 2: Response Format Consistency**

3. **Property 15-18: Intelligent Operation Routing**
   - Generate random parameter combinations
   - Verify correct operation type is selected
   - **Feature: fda-faers-database-gateway-integration, Property 15-18: Intelligent Operation Routing**

4. **Property 21-23: Filtering Properties**
   - Generate random filter parameters
   - Verify all results match filter criteria
   - **Feature: fda-faers-database-gateway-integration, Property 21-23: Filtering**

### Integration Tests

1. **test_faers_integration.py**: End-to-end integration tests
   - Test actual OpenFDA API calls (with rate limiting)
   - Test complete workflow from Lambda event to response
   - Test AgentCore Gateway invocation format
   - Test error scenarios with real API
   - Test multi-database session with FAERS and other tools

### Test Data

```python
TEST_CASES = {
    "adverse_event_searches": [
        {"drug_name": "trastuzumab", "expected_min_results": 5},
        {"drug_name": "aspirin", "expected_min_results": 10},
        {"drug_name": "pembrolizumab", "severity_filter": "serious", "expected_min_results": 3}
    ],
    "safety_profiles": [
        {"drug_name": "trastuzumab", "include_demographics": True},
        {"drug_name": "aspirin", "comparison_period": "5years"}
    ],
    "risk_factor_searches": [
        {"adverse_event": "cardiotoxicity", "drug_name": "trastuzumab"},
        {"adverse_event": "hepatotoxicity", "age_group": "elderly"}
    ],
    "comparative_analyses": [
        {"drug_names": ["aspirin", "ibuprofen"], "comparison_period": "2years"},
        {"drug_names": ["trastuzumab", "pertuzumab", "ado-trastuzumab"]}
    ],
    "timeline_analyses": [
        {"drug_name": "trastuzumab", "time_granularity": "quarter"},
        {"drug_name": "aspirin", "time_granularity": "year", "event_types": ["bleeding"]}
    ],
    "invalid_inputs": [
        {"drug_name": ""},  # Empty string
        {"drug_names": ["aspirin"]},  # Too few drugs for comparison
        {"drug_names": ["a", "b", "c", "d", "e", "f"]},  # Too many drugs
        {"limit": 1000}  # Exceeds max limit
    ]
}
```

## Security Considerations

### API Security

1. **No API Key Required**: 
   - OpenFDA API does not require authentication for public data
   - No API keys to manage or rotate
   - Public access with rate limiting guidelines

2. **Input Sanitization**:
   - Validate all user inputs before passing to OpenFDA API
   - Sanitize drug names and adverse event terms
   - Validate limit parameters, date ranges, and filter values

3. **Rate Limiting**:
   - Implement client-side rate limiting (0.25s delay between requests)
   - Exponential backoff for rate-limited responses
   - Monitor API usage to stay within limits

### AWS Security

1. **IAM Roles**: Minimal permissions following principle of least privilege
2. **VPC Configuration**: Lambda deployed in VPC if required for network security
3. **Encryption**: Encryption in transit for all API calls
4. **Logging**: Structured logging without sensitive data exposure

## Performance Considerations

### Optimization Strategies

1. **Connection Reuse**: HTTP session pooling for multiple requests
2. **Response Caching**: Optional caching of frequently requested safety data (future enhancement)
3. **Batch Processing**: Optimize multiple FAERS queries in sequence
4. **Timeout Configuration**: 30-second timeout for OpenFDA API calls
5. **JSON Parsing**: Efficient JSON parsing with standard library

### Scalability

1. **Lambda Concurrency**: Shared concurrency with other database tools
2. **Memory Allocation**: 1024 MB (same as current Database Gateway)
3. **Cold Start Optimization**: Minimize dependencies and initialization time
4. **Rate Limit Handling**: Queue requests if approaching OpenFDA rate limits

## Deployment Configuration

### Lambda Configuration Updates

```python
LAMBDA_CONFIG = {
    "runtime": "python3.11",
    "memory": 1024,  # MB (unchanged)
    "timeout": 300,  # seconds (5 minutes, unchanged)
    "environment_variables": {
        "LOG_LEVEL": "INFO",
        "OPENFDA_API_BASE_URL": "https://api.fda.gov/drug/event.json",
        "REQUEST_TIMEOUT": "30",
        "MAX_RETRIES": "3"
    }
}
```

### CDK Stack Updates

```typescript
// Update Database Gateway Lambda environment
this.lambdaFunction.addEnvironment('OPENFDA_API_BASE_URL', 
    'https://api.fda.gov/drug/event.json');

// Update tool schema to include FAERS tool
const toolSchema = agentcore.ToolSchema.fromLocalAsset(
    path.join(__dirname, "tool-schema.json")  // Now includes FAERS tool
);

// Update SSM parameter with new tool count
this.configParameter = new ssm.StringParameter(this, "GatewayConfig", {
    parameterName: "/gateways/database-gateway",
    stringValue: Fn.sub(
        JSON.stringify({
            gateway_id: "${GatewayId}",
            gateway_url: "${GatewayUrl}",
            tools_count: 37,  // Updated from 36 to 37 (added FAERS)
            description: "Database Gateway with comprehensive biomedical database access including FDA FAERS adverse event data",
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

# No new dependencies needed - FAERS functions use existing requests library
```

## Monitoring and Observability

### CloudWatch Metrics

1. **Request Metrics**: 
   - FAERS query count by operation type (adverse events, safety profile, risk factors, comparison, timeline)
   - Success rate for FAERS queries
   - Error rate by error category

2. **Performance Metrics**:
   - OpenFDA API response time
   - Lambda execution time for FAERS queries
   - Rate limiting events

3. **Business Metrics**:
   - Most searched drugs
   - Most searched adverse events
   - Safety profile trends over time

### Logging Strategy

```python
LOGGING_CONFIG = {
    "level": "INFO",
    "format": "structured_json",
    "fields": [
        "timestamp", "request_id", "tool_name", "operation_type", "parameters",
        "response_time", "success", "error_type", "result_count"
    ]
}

# Example log entry
{
    "timestamp": "2025-01-09T10:30:00Z",
    "request_id": "abc-123",
    "tool_name": "query_faers",
    "operation_type": "adverse_events",
    "parameters": {"drug_name": "trastuzumab", "limit": 50},
    "response_time": 1.8,
    "success": true,
    "result_count": 42
}
```

### Alerting

1. **Error Rate Alerts**: Alert when FAERS error rate exceeds 10%
2. **Performance Alerts**: Alert when OpenFDA response time exceeds 30 seconds
3. **API Limit Alerts**: Alert when approaching OpenFDA rate limits
4. **Integration Health**: Monitor successful integration with other database tools

## Migration Strategy

### Phase 1: Code Migration (Week 1)

1. Add query_faers function to `gateways/database/function/database.py`
2. Add helper functions (_search_adverse_events_by_drug, _get_drug_safety_profile, etc.)
3. Update Lambda handler routing in `lambda_function.py`
4. Add FAERS tool to `tool-schema.json`
5. No new dependencies needed (requests already available)

### Phase 2: Testing (Week 1-2)

1. Write unit tests for query_faers and helper functions
2. Write property-based tests for correctness properties
3. Write integration tests for Lambda handler routing
4. Test FAERS queries alongside other database queries
5. Verify error handling and response formats
6. Test rate limiting and retry logic

### Phase 3: Infrastructure Updates (Week 2)

1. Update CDK stack with FAERS environment variables
2. Deploy updated Database Gateway Lambda
3. Verify tool schema includes FAERS tool
4. Test AgentCore Gateway integration

### Phase 4: Agent Migration (Week 2-3)

1. Update agents to use Database Gateway for FAERS queries
2. Test agent workflows with integrated FAERS tool
3. Monitor for any issues or regressions
4. Gather feedback from users

### Phase 5: Deprecation (Week 3-4)

1. Mark standalone FAERS Lambda as deprecated
2. Update documentation to reflect unified gateway
3. Remove standalone FAERS infrastructure
4. Archive standalone FAERS code for reference

## Rollback Plan

If issues are discovered during migration:

1. **Immediate Rollback**: Revert CDK stack to previous version
2. **Agent Rollback**: Update agents to use standalone FAERS tool
3. **Investigation**: Analyze logs and metrics to identify root cause
4. **Fix and Retry**: Address issues and retry migration

## Success Criteria

The integration is considered successful when:

1. All FAERS search functionality works through Database Gateway
2. Response formats match other database tools
3. Error handling is consistent across all tools
4. Performance is equivalent to standalone tool
5. All tests pass (unit, property-based, and integration)
6. Agents successfully use integrated FAERS tool
7. No increase in error rates or latency
8. Standalone FAERS infrastructure is removed

## Integration Points

### OpenFDA FAERS API

- Base URL: `https://api.fda.gov/drug/event.json`
- Authentication: None required (public API)
- Rate Limits: Reasonable use (no hard limit specified)
- Response Format: JSON

### Database Gateway

- Consistent tool naming: `query_*`
- Standard response format with success, operation_type, data, metadata
- Error handling following gateway patterns
- Logging and monitoring integration

### AgentCore Gateway

- Tool registration through CDK stack
- Lambda target configuration with updated tool schema
- Request/response format following AgentCore standards
- Compatible with multi-agent workflows

### Platform Integration

- Consistent with other biomedical tools (PubMed, USPTO, ChEMBL, STRING)
- Shared utility functions for common operations
- Standard logging and monitoring patterns
- Compatible with unified research agent workflows
