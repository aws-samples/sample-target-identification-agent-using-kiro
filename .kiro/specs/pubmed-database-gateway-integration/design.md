# Design Document

## Overview

The PubMed Database Gateway Integration consolidates the standalone PubMed Literature Search Tool into the unified Database Gateway Lambda function. This integration enables pharmaceutical researchers to access PubMed literature alongside 35+ other biomedical databases through a single AgentCore Gateway endpoint. The design implements a **single `query_pubmed` function** that intelligently handles different search types (topic, drug, biomarker, clinical trials) based on the parameters provided, following the same pattern as `query_uspto`, `query_chembl`, and other database tools. This preserves all existing PubMed functionality while eliminating duplicate infrastructure and providing a consistent interface for multi-database research workflows.

## Architecture

### High-Level Architecture

```
AI Agents → AWS Bedrock AgentCore Gateway → Database Gateway Lambda → PubMed E-utilities API
                                          ├─→ UniProt API
                                          ├─→ ChEMBL API
                                          ├─→ STRING API
                                          ├─→ USPTO API
                                          └─→ 30+ other databases
```

### Current State (Before Integration)

```
lib/stacks/backend/
├── agentcore-database-gateway/          # Unified gateway for 35+ databases
│   ├── index.ts                         # CDK stack
│   └── tool-schema.json                 # Tool definitions
├── agentcore-pubmed-tool.ts             # Standalone PubMed CDK stack
└── agentcore-tools/
    └── pubmed-search/                   # Standalone PubMed Lambda
        ├── index.py                     # PubMed Lambda handler
        ├── tool-schema.json             # PubMed tool definitions
        └── requirements.txt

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
│   └── tool-schema.json                 # Tool definitions (includes PubMed)
└── agentcore-tools/
    └── pubmed-search/                   # DEPRECATED - to be removed
        └── README.md                    # Migration notice

gateways/database/function/
├── lambda_function.py                   # Database gateway handler (updated)
├── database.py                          # 35+ database functions + PubMed
└── requirements.txt                     # Updated dependencies (no changes needed)
```

## Components and Interfaces

### 1. PubMed Query Function (in database.py)

Following the same pattern as other database tools (query_uniprot, query_chembl, query_uspto, etc.), PubMed will be implemented as a **single function** in `database.py` that intelligently handles different search types based on the parameters provided:

```python
def query_pubmed(
    prompt: Optional[str] = None,
    topic: Optional[str] = None,
    drug_name: Optional[str] = None,
    biomarker: Optional[str] = None,
    intervention: Optional[str] = None,
    focus_areas: Optional[List[str]] = None,
    disease_context: Optional[str] = None,
    condition: Optional[str] = None,
    limit: int = 20,
    years_back: int = 5
) -> Dict[str, Any]:
    """
    Query PubMed literature database with flexible search parameters.
    
    Supports both natural language queries (via prompt) and structured searches
    (via specific parameters like topic, drug_name, biomarker, intervention).
    
    Args:
        prompt: Natural language query (e.g., "Find literature on HER2 cardiotoxicity")
        topic: Research topic to search for (e.g., "HER2 signaling", "cardiotoxicity")
        drug_name: Drug or compound name (e.g., "trastuzumab", "aspirin")
        biomarker: Biomarker name (e.g., "HER2", "BRCA1")
        intervention: Intervention or treatment for clinical trials (e.g., "pembrolizumab")
        focus_areas: Optional list of focus areas for drug searches (e.g., ["toxicity", "mechanism"])
        disease_context: Optional disease context for biomarker searches (e.g., "breast cancer")
        condition: Optional condition for clinical trial searches (e.g., "melanoma")
        limit: Maximum number of articles to return (default: 20, max: 100)
        years_back: Number of years to look back (default: 5)
    
    Returns:
        Dict containing article results with PMIDs, titles, abstracts, authors, and agent summaries
    """
    # Implementation follows same pattern as query_uniprot, query_chembl, query_uspto
    # - Determine search type based on which parameters are provided
    # - Build appropriate PubMed E-utilities query
    # - Execute search and fetch article details
    # - Process and format results with relevance scores
    # - Return structured response
```

### 2. Implementation Pattern (Following Other Database Tools)

The PubMed function will follow the exact same pattern as `query_uniprot`, `query_chembl`, `query_uspto`, and other database tools:

```python
def query_pubmed(
    prompt: Optional[str] = None,
    topic: Optional[str] = None,
    drug_name: Optional[str] = None,
    biomarker: Optional[str] = None,
    intervention: Optional[str] = None,
    focus_areas: Optional[List[str]] = None,
    disease_context: Optional[str] = None,
    condition: Optional[str] = None,
    limit: int = 20,
    years_back: int = 5
) -> Dict[str, Any]:
    """Query PubMed literature database with flexible search parameters"""
    
    # PubMed E-utilities configuration
    esearch_url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"
    efetch_url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"
    
    # Determine search type and build query based on parameters
    search_type = None
    search_term = None
    base_query = None
    
    if prompt:
        # Natural language query - treat as general topic search
        search_type = "prompt"
        search_term = prompt
        base_query = f'"{prompt}"[Title/Abstract]'
    elif topic:
        # General topic search
        search_type = "topic"
        search_term = topic
        base_query = f'"{topic}"[Title/Abstract]'
    elif drug_name:
        # Drug-specific search
        search_type = "drug"
        search_term = drug_name
        base_query = f'"{drug_name}"[Title/Abstract]'
        if focus_areas:
            focus_terms = " OR ".join([f'"{area}"[Title/Abstract]' for area in focus_areas])
            base_query = f"({base_query}) AND ({focus_terms})"
    elif biomarker:
        # Biomarker search
        search_type = "biomarker"
        search_term = biomarker
        base_query = f'"{biomarker}"[Title/Abstract] AND ("biomarker"[Title/Abstract] OR "marker"[Title/Abstract])'
        if disease_context:
            base_query = f'({base_query}) AND ("{disease_context}"[Title/Abstract])'
    elif intervention:
        # Clinical trial search
        search_type = "clinical_trial"
        search_term = intervention
        trial_terms = [
            "clinical trial[Publication Type]",
            "randomized controlled trial[Publication Type]",
            "systematic review[Publication Type]",
            "meta-analysis[Publication Type]"
        ]
        base_query = f'"{intervention}"[Title/Abstract] AND ({" OR ".join(trial_terms)})'
        if condition:
            base_query = f'({base_query}) AND ("{condition}"[Title/Abstract])'
    else:
        return {
            "success": False,
            "error": "At least one search parameter must be provided",
            "supported_parameters": ["prompt", "topic", "drug_name", "biomarker", "intervention"]
        }
    
    # Enforce max limit
    limit = min(limit, 100)
    
    # Build date filter
    end_date = datetime.now()
    start_date = end_date - timedelta(days=years_back * 365)
    date_filter = f"({start_date.strftime('%Y/%m/%d')}[PDAT]:{end_date.strftime('%Y/%m/%d')}[PDAT])"
    
    # Complete search query
    search_query = f"({base_query}) AND {date_filter}"
    
    try:
        # Step 1: Search for PMIDs
        search_params = {
            "db": "pubmed",
            "term": search_query,
            "retmax": limit,
            "retmode": "xml",
            "sort": "relevance",
            "tool": "target-id-platform",
            "email": "research@example.com"
        }
        
        response = requests.get(esearch_url, params=search_params, timeout=30)
        response.raise_for_status()
        
        # Parse PMIDs from XML
        root = ET.fromstring(response.content)
        pmids = [id_elem.text for id_elem in root.findall(".//Id")]
        
        if not pmids:
            return {
                "success": False,
                "message": f"No literature found for {search_type}: {search_term}",
                "search_type": search_type,
                "search_term": search_term,
                "search_query": search_query
            }
        
        # Step 2: Fetch article details
        fetch_params = {
            "db": "pubmed",
            "id": ",".join(pmids),
            "retmode": "xml",
            "rettype": "abstract",
            "tool": "target-id-platform",
            "email": "research@example.com"
        }
        
        fetch_response = requests.get(efetch_url, params=fetch_params, timeout=30)
        fetch_response.raise_for_status()
        
        # Step 3: Parse and process articles
        articles = _parse_pubmed_articles(fetch_response.content, search_term)
        
        # Step 4: Generate agent-friendly summary
        summary = _generate_literature_summary(articles, search_term, search_type)
        
        return {
            "success": True,
            "search_type": search_type,
            "search_term": search_term,
            "search_query": search_query,
            "total_results": len(articles),
            "articles": articles,
            "agent_summary": summary,
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        return {
            "success": False,
            "error": f"PubMed search failed: {str(e)}",
            "search_type": search_type,
            "search_term": search_term,
            "query_parameters": {k: v for k, v in locals().items() if v is not None}
        }


def _parse_pubmed_articles(xml_content: bytes, search_term: str) -> List[Dict[str, Any]]:
    """Parse PubMed XML response into structured articles"""
    root = ET.fromstring(xml_content)
    articles = []
    
    for article_elem in root.findall(".//PubmedArticle"):
        try:
            # Extract PMID
            pmid_elem = article_elem.find(".//PMID")
            pmid = pmid_elem.text if pmid_elem is not None else None
            
            article_elem_inner = article_elem.find(".//Article")
            if article_elem_inner is None:
                continue
            
            # Extract title
            title_elem = article_elem_inner.find(".//ArticleTitle")
            title = title_elem.text if title_elem is not None else "No title available"
            
            # Extract abstract
            abstract_elem = article_elem_inner.find(".//Abstract/AbstractText")
            abstract = abstract_elem.text if abstract_elem is not None else "No abstract available"
            
            # Extract authors (limit to 3)
            authors = []
            for author_elem in article_elem_inner.findall(".//Author")[:3]:
                lastname_elem = author_elem.find(".//LastName")
                forename_elem = author_elem.find(".//ForeName")
                if lastname_elem is not None:
                    lastname = lastname_elem.text or ""
                    forename = forename_elem.text if forename_elem is not None else ""
                    authors.append(f"{forename} {lastname}".strip())
            
            # Extract journal and date
            journal_elem = article_elem_inner.find(".//Journal/Title")
            journal = journal_elem.text if journal_elem is not None else "Unknown journal"
            
            pub_date_elem = article_elem_inner.find(".//PubDate/Year")
            pub_year = pub_date_elem.text if pub_date_elem is not None else None
            
            # Extract keywords (limit to 5)
            keywords = []
            for keyword_elem in article_elem.findall(".//Keyword")[:5]:
                if keyword_elem.text:
                    keywords.append(keyword_elem.text)
            
            # Calculate relevance score
            relevance_score = _calculate_relevance_score(title, abstract, keywords, search_term)
            
            # Classify research type
            research_type = _classify_research_type(title, abstract)
            
            # Assess publication recency
            recency = _assess_recency(pub_year)
            
            article = {
                "pmid": pmid,
                "title": title,
                "abstract": abstract,
                "authors": authors,
                "journal": journal,
                "publication_year": pub_year,
                "keywords": keywords,
                "pubmed_url": f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/" if pmid else None,
                "agent_summary": {
                    "relevance_score": relevance_score,
                    "research_type": research_type,
                    "publication_recency": recency,
                    "clinical_relevance": "Moderate",
                    "key_findings": ["Analysis available in full abstract"]
                }
            }
            
            articles.append(article)
            
        except Exception as e:
            logger.error(f"Failed to parse article: {str(e)}")
            continue
    
    # Sort by relevance score
    articles.sort(key=lambda x: x["agent_summary"]["relevance_score"], reverse=True)
    return articles


def _calculate_relevance_score(title: str, abstract: str, keywords: List[str], search_term: str) -> float:
    """Calculate relevance score for an article"""
    if not search_term:
        return 0.0
    
    score = 0.0
    search_term_lower = search_term.lower()
    
    # Title relevance (highest weight)
    if search_term_lower in (title or "").lower():
        score += 3.0
    
    # Abstract relevance
    if search_term_lower in (abstract or "").lower():
        score += 2.0
    
    # Keyword relevance
    keywords_lower = [kw.lower() for kw in keywords if kw]
    if any(search_term_lower in kw for kw in keywords_lower):
        score += 1.5
    
    return round(score, 2)


def _classify_research_type(title: str, abstract: str) -> str:
    """Classify research type based on content"""
    text_content = f"{title or ''} {abstract or ''}".lower()
    
    if any(term in text_content for term in ["clinical trial", "randomized", "rct"]):
        return "Clinical Trial"
    elif any(term in text_content for term in ["meta-analysis", "systematic review"]):
        return "Meta-Analysis/Review"
    elif any(term in text_content for term in ["in vitro", "cell culture"]):
        return "In Vitro Study"
    elif any(term in text_content for term in ["animal model", "mouse", "rat"]):
        return "Animal Study"
    else:
        return "Basic Research"


def _assess_recency(pub_year: Optional[str]) -> str:
    """Assess publication recency"""
    if not pub_year:
        return "Unknown"
    
    try:
        year_diff = datetime.now().year - int(pub_year)
        if year_diff <= 1:
            return "Very Recent"
        elif year_diff <= 3:
            return "Recent"
        elif year_diff <= 5:
            return "Moderately Recent"
        else:
            return "Older"
    except (ValueError, TypeError):
        return "Unknown"


def _generate_literature_summary(articles: List[Dict[str, Any]], search_term: str) -> Dict[str, Any]:
    """Generate agent-friendly summary of literature results"""
    summary = {
        "total_articles": len(articles),
        "search_term": search_term,
        "research_trends": {},
        "recent_articles": 0
    }
    
    for article in articles:
        # Count research types
        research_type = article.get("agent_summary", {}).get("research_type", "Unknown")
        summary["research_trends"][research_type] = summary["research_trends"].get(research_type, 0) + 1
        
        # Count recent articles
        if article.get("agent_summary", {}).get("publication_recency") in ["Very Recent", "Recent"]:
            summary["recent_articles"] += 1
    
    return summary
```

**Key Simplifications:**
1. **Single function** - just one `query_pubmed` function in `database.py`
2. **No separate client class** - no `pubmed_client.py` file needed
3. **Follows established pattern** - same structure as `query_uniprot`, `query_chembl`, `query_uspto`
4. **Intelligent routing** - determines search type based on which parameters are provided
5. **Simpler to maintain** - all logic in one place
6. **Uses existing requests library** - no new dependencies

### 3. Lambda Handler Updates (lambda_function.py)

Add PubMed tool routing to the existing handler (single tool, just like query_uspto):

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
            result = query_pubmed(
                prompt=event.get('prompt'),
                topic=event.get('topic'),
                drug_name=event.get('drug_name'),
                biomarker=event.get('biomarker'),
                intervention=event.get('intervention'),
                focus_areas=event.get('focus_areas'),
                disease_context=event.get('disease_context'),
                condition=event.get('condition'),
                limit=event.get('limit', 20),
                years_back=event.get('years_back', 5)
            )
        else:
            return {
                'statusCode': 400,
                'body': json.dumps({
                    'error': f'Unknown tool: {tool_name}',
                    'available_tools': [
                        # ... existing tools ...
                        'query_pubmed'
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

Add single PubMed tool definition to the Database Gateway schema (just like query_uspto):

```json
{
  "name": "query_pubmed",
  "description": "Query the PubMed literature database for biomedical research articles. Supports searching by research topic, drug name, biomarker, or clinical trial intervention. Returns articles with PMIDs, titles, abstracts, authors, publication details, and agent-friendly summaries including relevance scores and research type classification. Intelligently handles different search types based on provided parameters.",
  "inputSchema": {
    "type": "object",
    "properties": {
      "prompt": {
        "type": "string",
        "description": "Natural language query for literature search (e.g., 'Find literature on HER2 cardiotoxicity', 'Research on BRCA1 mutations in breast cancer')"
      },
      "topic": {
        "type": "string",
        "description": "Research topic to search for (e.g., 'HER2 signaling', 'cardiotoxicity mechanisms', 'BRCA1 mutations')"
      },
      "drug_name": {
        "type": "string",
        "description": "Drug or compound name for drug-specific literature (e.g., 'trastuzumab', 'aspirin', 'pembrolizumab')"
      },
      "biomarker": {
        "type": "string",
        "description": "Biomarker name for biomarker literature (e.g., 'HER2', 'BRCA1', 'PD-L1')"
      },
      "intervention": {
        "type": "string",
        "description": "Intervention or treatment name for clinical trial literature (e.g., 'pembrolizumab', 'chemotherapy', 'immunotherapy')"
      },
      "focus_areas": {
        "type": "array",
        "items": {"type": "string"},
        "description": "Optional list of focus areas for drug searches (e.g., ['toxicity', 'mechanism of action', 'clinical trials'])"
      },
      "disease_context": {
        "type": "string",
        "description": "Optional disease context for biomarker searches (e.g., 'breast cancer', 'melanoma')"
      },
      "condition": {
        "type": "string",
        "description": "Optional condition for clinical trial searches (e.g., 'melanoma', 'breast cancer')"
      },
      "limit": {
        "type": "integer",
        "description": "Maximum number of articles to return (default: 20, max: 100)"
      },
      "years_back": {
        "type": "integer",
        "description": "Number of years to look back for publications (default: 5)"
      }
    },
    "required": []
  }
}
```

## Data Models

### Article Search Response

```python
@dataclass
class Article:
    pmid: str
    title: str
    abstract: str
    authors: List[str]
    journal: str
    publication_year: Optional[str]
    keywords: List[str]
    pubmed_url: str
    agent_summary: ArticleSummary

@dataclass
class ArticleSummary:
    relevance_score: float
    research_type: str
    publication_recency: str
    clinical_relevance: str
    key_findings: List[str]

@dataclass
class LiteratureSearchResponse:
    success: bool
    topic: str  # or drug_name, biomarker, intervention
    search_query: str
    total_results: int
    articles: List[Article]
    agent_summary: Dict[str, Any]
    timestamp: str
```

### Agent-Friendly Summary

```python
@dataclass
class LiteratureSummary:
    total_articles: int
    search_term: str
    research_trends: Dict[str, int]  # Research type -> count
    recent_articles: int
```

### Research Type Classification

```python
RESEARCH_TYPES = [
    "Clinical Trial",
    "Meta-Analysis/Review",
    "In Vitro Study",
    "Animal Study",
    "Basic Research"
]
```

## Error Handling

### Error Categories

1. **Input Validation Errors**: Empty or invalid search terms, invalid limits
2. **API Communication Errors**: PubMed E-utilities timeouts, rate limiting, service unavailable
3. **Data Processing Errors**: Malformed XML responses, parsing failures
4. **No Results**: Valid query but no matching articles found

### Error Response Format

Following the Database Gateway standard:

```python
{
    "success": False,
    "error": "PubMed search failed: Connection timeout",
    "error_category": "CONNECTION_ERROR",
    "suggestions": [
        "Check internet connectivity",
        "Retry the request after a brief delay",
        "Verify PubMed E-utilities service is available"
    ],
    "query_parameters": {"topic": "HER2 signaling", "limit": 10},
    "timestamp": "2025-01-09T10:30:00Z"
}
```

### Retry Logic

- Exponential backoff for rate-limited requests (429 status)
- Maximum 3 retry attempts for transient failures (500, 502, 503, 504)
- Rate limiting delay of 0.34 seconds between requests (NCBI guideline: 3 requests/second)
- Circuit breaker pattern for persistent API failures

## Testing Strategy

### Unit Tests

Test files to be created in `gateways/database/function/`:

1. **test_database_pubmed.py**: Test database module PubMed functions
   - Test search_literature_by_topic with various inputs
   - Test search_drug_literature with focus areas
   - Test search_biomarker_literature with disease context
   - Test search_clinical_trials_literature with conditions
   - Test input validation and error handling
   - Test relevance score calculation
   - Test research type classification
   - Test recency assessment

2. **test_lambda_pubmed_routing.py**: Test Lambda handler routing
   - Test tool name extraction and routing
   - Test parameter passing to PubMed functions
   - Test response formatting
   - Test error handling in handler

### Integration Tests

1. **test_pubmed_integration.py**: End-to-end integration tests
   - Test actual PubMed E-utilities API calls (with rate limiting)
   - Test complete workflow from Lambda event to response
   - Test AgentCore Gateway invocation format
   - Test error scenarios with real API

### Test Data

```python
TEST_CASES = {
    "topic_searches": [
        {"topic": "HER2 signaling", "expected_min_results": 5},
        {"topic": "cardiotoxicity", "expected_min_results": 5},
        {"topic": "BRCA1 mutations", "expected_min_results": 5}
    ],
    "drug_searches": [
        {"drug_name": "trastuzumab", "expected_min_results": 10},
        {"drug_name": "aspirin", "expected_min_results": 20},
        {"drug_name": "pembrolizumab", "focus_areas": ["toxicity"], "expected_min_results": 5}
    ],
    "biomarker_searches": [
        {"biomarker": "HER2", "disease_context": "breast cancer", "expected_min_results": 10},
        {"biomarker": "PD-L1", "expected_min_results": 10}
    ],
    "clinical_trial_searches": [
        {"intervention": "pembrolizumab", "condition": "melanoma", "expected_min_results": 5},
        {"intervention": "chemotherapy", "expected_min_results": 10}
    ],
    "invalid_inputs": [
        {"topic": ""},  # Empty string
        {"drug_name": None},  # None value
        {"limit": 1000}  # Exceeds max limit
    ]
}
```

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system-essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*


### Property 1: PubMed Tool Routing Correctness
*For any* PubMed tool invocation (search_literature_by_topic, search_drug_literature, search_biomarker_literature, search_clinical_trials_literature), when the Lambda handler receives the invocation, it should correctly route to the corresponding PubMed query function and return a successful response.
**Validates: Requirements 1.1, 8.1, 8.2**

### Property 2: Response Format Consistency
*For any* successful database query (PubMed or other databases), the response structure should contain the same top-level keys (success, query parameters, results, timestamp) regardless of which database is queried.
**Validates: Requirements 1.2, 8.3**

### Property 3: Error Isolation
*For any* PubMed API failure, other database tools (UniProt, ChEMBL, STRING, USPTO, etc.) should continue to function normally and return successful responses when queried.
**Validates: Requirements 1.3**

### Property 4: Multi-Database Session Support
*For any* sequence of database queries, PubMed queries should be successfully executable before, after, and interleaved with queries to other databases in the same session.
**Validates: Requirements 1.4**

### Property 5: Functionality Preservation
*For any* PubMed search operation (topic, drug, biomarker, clinical trials), the integrated version should produce equivalent results to the standalone version when given the same inputs.
**Validates: Requirements 2.1, 2.3**

### Property 6: Error Handling Consistency
*For any* error condition (invalid input, API failure, timeout), PubMed functions should return error responses with the same structure (success=false, error, suggestions) as other database functions.
**Validates: Requirements 2.4**

### Property 7: Parameter Naming Consistency
*For any* tool definition in the tool schema, parameter names for common concepts (like result limits) should be consistent across all database tools (e.g., all use "limit" not a mix of "limit", "max_results", "count").
**Validates: Requirements 3.3**

### Property 8: Topic Search Functionality
*For any* non-empty research topic, the search_literature_by_topic function should query PubMed and either return matching articles or return a no-results response with success=false.
**Validates: Requirements 4.1**

### Property 9: Article Result Completeness
*For any* article returned in search results, it should contain all required fields: pmid, title, abstract, authors (list), journal, publication_year, keywords (list), pubmed_url, and agent_summary.
**Validates: Requirements 4.2, 15.1, 15.2**

### Property 10: Relevance Sorting
*For any* PubMed search with multiple results, all results should include a relevance_score field in the agent_summary, and results should be sorted in descending order by relevance_score.
**Validates: Requirements 4.4**

### Property 11: Drug Search Functionality
*For any* non-empty drug name, the search_drug_literature function should query PubMed and either return matching articles or return a no-results response with success=false.
**Validates: Requirements 5.1**

### Property 12: Focus Area Filtering
*For any* drug search with specified focus_areas, the search query should include those focus areas, and results should be filtered accordingly.
**Validates: Requirements 5.2**

### Property 13: Biomarker Search Functionality
*For any* non-empty biomarker name, the search_biomarker_literature function should query PubMed and either return matching articles or return a no-results response with success=false.
**Validates: Requirements 6.1**

### Property 14: Disease Context Filtering
*For any* biomarker search with specified disease_context, the search query should include that disease context, and results should be filtered accordingly.
**Validates: Requirements 6.2**

### Property 15: Clinical Trial Search Functionality
*For any* non-empty intervention name, the search_clinical_trials_literature function should query PubMed and either return matching articles or return a no-results response with success=false.
**Validates: Requirements 7.1**

### Property 16: Publication Type Prioritization
*For any* clinical trial search that returns results, articles with publication types of "Clinical Trial", "Meta-Analysis/Review", or "RCT" should appear before other research types in the results.
**Validates: Requirements 7.3**

### Property 17: Summary Statistics Presence
*For any* successful PubMed search that returns results, the response should include an agent_summary field containing summary statistics (total_articles, search_term, research_trends, recent_articles).
**Validates: Requirements 10.1**

### Property 18: Research Trends Analysis
*For any* successful PubMed search that returns multiple results (>1), the agent_summary should include a research_trends field mapping research types to counts.
**Validates: Requirements 10.2**

### Property 19: Relevance Score Calculation
*For any* article where the search term appears in the title, the relevance_score should be higher than for articles where the search term only appears in the abstract.
**Validates: Requirements 10.3**

### Property 20: Date Range Filtering
*For any* PubMed search with a specified years_back parameter, all returned articles should have publication_year values within that timeframe from the current year.
**Validates: Requirements 14.1**

### Property 21: Result Limit Enforcement
*For any* PubMed query with a specified limit parameter, the number of articles returned should not exceed the specified limit, and should not exceed the maximum limit of 100 regardless of the requested limit.
**Validates: Requirements 4.2, 5.1, 6.1, 7.1**

## Security Considerations

### API Security

1. **No API Key Required**: 
   - PubMed E-utilities API does not require authentication
   - No API keys to manage or rotate
   - Public access with rate limiting guidelines

2. **Input Sanitization**:
   - Validate all user inputs before passing to PubMed API
   - Sanitize search queries to prevent injection attacks
   - Validate limit parameters and date ranges

3. **Rate Limiting**:
   - Implement client-side rate limiting (0.34s delay between requests)
   - Respect NCBI guideline of 3 requests per second
   - Exponential backoff for rate-limited responses
   - Include tool and email parameters in API requests

### AWS Security

1. **IAM Roles**: Minimal permissions following principle of least privilege
2. **VPC Configuration**: Lambda deployed in VPC if required for network security
3. **Encryption**: Encryption in transit for all API calls
4. **Logging**: Structured logging without sensitive data exposure

## Performance Considerations

### Optimization Strategies

1. **Connection Reuse**: HTTP session pooling for multiple requests
2. **Response Caching**: Optional caching of frequently requested literature (future enhancement)
3. **Batch Processing**: Optimize multiple PubMed queries in sequence
4. **Timeout Configuration**: 30-second timeout for PubMed API calls
5. **XML Parsing**: Efficient XML parsing with ElementTree

### Scalability

1. **Lambda Concurrency**: Shared concurrency with other database tools
2. **Memory Allocation**: 1024 MB (same as current Database Gateway)
3. **Cold Start Optimization**: Minimize dependencies and initialization time
4. **Rate Limit Handling**: Queue requests if approaching NCBI rate limits

## Deployment Configuration

### Lambda Configuration Updates

```python
LAMBDA_CONFIG = {
    "runtime": "python3.11",
    "memory": 1024,  # MB (unchanged)
    "timeout": 300,  # seconds (5 minutes, unchanged)
    "environment_variables": {
        "LOG_LEVEL": "INFO",
        "PUBMED_API_BASE_URL": "https://eutils.ncbi.nlm.nih.gov/entrez/eutils",
        "REQUEST_TIMEOUT": "30",
        "MAX_RETRIES": "3"
    }
}
```

### CDK Stack Updates

```typescript
// Update Database Gateway Lambda environment
this.lambdaFunction.addEnvironment('PUBMED_API_BASE_URL', 
    'https://eutils.ncbi.nlm.nih.gov/entrez/eutils');

// Update tool schema to include PubMed tools
const toolSchema = agentcore.ToolSchema.fromLocalAsset(
    path.join(__dirname, "tool-schema.json")  // Now includes PubMed tools
);

// Update SSM parameter with new tool count
this.configParameter = new ssm.StringParameter(this, "GatewayConfig", {
    parameterName: "/gateways/database-gateway",
    stringValue: Fn.sub(
        JSON.stringify({
            gateway_id: "${GatewayId}",
            gateway_url: "${GatewayUrl}",
            tools_count: 36,  // Updated from 35 to 36 (added 1 PubMed tool)
            description: "Database Gateway with comprehensive biomedical database access including PubMed literature search",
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

# No new dependencies needed - PubMed functions use existing requests library
# xml.etree.ElementTree is part of Python standard library
```

## Monitoring and Observability

### CloudWatch Metrics

1. **Request Metrics**: 
   - PubMed query count by tool type (topic, drug, biomarker, clinical trials)
   - Success rate for PubMed queries
   - Error rate by error category

2. **Performance Metrics**:
   - PubMed API response time
   - Lambda execution time for PubMed queries
   - Rate limiting events

3. **Business Metrics**:
   - Most searched topics/drugs/biomarkers
   - Literature search trends over time
   - Research type distribution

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
    "tool_name": "search_drug_literature",
    "parameters": {"drug_name": "trastuzumab", "limit": 20},
    "response_time": 2.1,
    "success": true,
    "result_count": 18,
    "pmids_found": ["12345678", "23456789", ...]
}
```

### Alerting

1. **Error Rate Alerts**: Alert when PubMed error rate exceeds 10%
2. **Performance Alerts**: Alert when PubMed response time exceeds 30 seconds
3. **API Limit Alerts**: Alert when approaching NCBI rate limits (>2.5 requests/second sustained)
4. **Integration Health**: Monitor successful integration with other database tools

## Migration Strategy

### Phase 1: Code Migration (Week 1)

1. Add PubMed query functions to `gateways/database/function/database.py`
2. Update Lambda handler routing in `lambda_function.py`
3. Add PubMed tools to `tool-schema.json`
4. No new dependencies needed (requests and xml.etree already available)

### Phase 2: Testing (Week 1-2)

1. Write unit tests for PubMed query functions
2. Write integration tests for Lambda handler routing
3. Test PubMed queries alongside other database queries
4. Verify error handling and response formats
5. Test rate limiting and retry logic

### Phase 3: Infrastructure Updates (Week 2)

1. Update CDK stack with PubMed environment variables
2. Deploy updated Database Gateway Lambda
3. Verify tool schema includes PubMed tools
4. Test AgentCore Gateway integration

### Phase 4: Agent Migration (Week 2-3)

1. Update agents to use Database Gateway for PubMed queries
2. Test agent workflows with integrated PubMed tools
3. Monitor for any issues or regressions
4. Gather feedback from users

### Phase 5: Deprecation (Week 3-4)

1. Mark standalone PubMed Lambda as deprecated
2. Update documentation to reflect unified gateway
3. Remove standalone PubMed infrastructure
4. Archive standalone PubMed code for reference

## Rollback Plan

If issues are discovered during migration:

1. **Immediate Rollback**: Revert CDK stack to previous version
2. **Agent Rollback**: Update agents to use standalone PubMed tool
3. **Investigation**: Analyze logs and metrics to identify root cause
4. **Fix and Retry**: Address issues and retry migration

## Success Criteria

The integration is considered successful when:

1. All PubMed search functionality works through Database Gateway
2. Response formats match other database tools
3. Error handling is consistent across all tools
4. Performance is equivalent to standalone tool
5. All tests pass (unit and integration)
6. Agents successfully use integrated PubMed tools
7. No increase in error rates or latency
8. Standalone PubMed infrastructure is removed

## Integration Points

### PubMed E-utilities API

- Base URL: `https://eutils.ncbi.nlm.nih.gov/entrez/eutils`
- Authentication: None required (public API)
- Rate Limits: 3 requests per second (NCBI guideline)
- Response Format: XML

### Database Gateway

- Consistent tool naming: `search_*`
- Standard response format with success, data, metadata
- Error handling following gateway patterns
- Logging and monitoring integration

### AgentCore Gateway

- Tool registration through CDK stack
- Lambda target configuration with updated tool schema
- Request/response format following AgentCore standards
- Compatible with multi-agent workflows

### Platform Integration

- Consistent with other biomedical tools (FDA, USPTO, ChEMBL, STRING)
- Shared utility functions for common operations
- Standard logging and monitoring patterns
- Compatible with unified research agent workflows
