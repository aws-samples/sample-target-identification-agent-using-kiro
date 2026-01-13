# PubMed Literature Search Tool (Optimized)

## Overview

The PubMed Literature Search Tool is an optimized Lambda-based service that provides streamlined access to the PubMed database through the NCBI E-utilities API. It's designed specifically for AI agents and biomedical researchers to search, analyze, and extract insights from medical literature with enhanced performance and simplified architecture.

## Features

- **Optimized Literature Search**: Unified search architecture supporting topic-based, drug-specific, biomarker, and clinical trial searches
- **Streamlined Data Processing**: Simplified response format optimized for AI agent consumption with essential relevance scoring
- **Essential Analysis**: Core analysis features for literature categorization and research trend identification
- **Rate Limiting Protection**: Built-in compliance with PubMed API rate limits (3 requests/second)
- **Unified Search Strategy**: Single search method with consistent query optimization across all search types
- **Structured Responses**: Processed data with simplified analysis and research classifications

## Key Optimizations

- **Unified Search Architecture**: Single `_unified_search` method consolidates all search functionality
- **Simplified Processing**: Streamlined article processing focusing on essential metadata
- **Performance Enhancements**: Reduced code complexity and optimized response structures
- **Essential Analysis**: Core analysis features without verbose implementations
- **Minimal Implementation**: Focus on critical functionality for improved maintainability

## Architecture

The tool is implemented as:

- **Lambda Function**: Core PubMed API integration and literature analysis
- **Tool Schema**: JSON schema defining the available tools and their parameters
- **Agentcore Gateway Target**: MCP-compatible endpoint for agent access with Cognito JWT authorization

## Security & Authentication

The PubMed Gateway is secured with **Cognito JWT Authorization** for production deployments:

- **User Pool**: `us-east-1_q2aZSmcBv` (us-east-1 region)
- **Client ID**: `48o1upoigjafa8slbc4pfpiu0f`
- **Authentication Method**: JWT tokens via Cognito User Pool
- **Discovery URL**: `https://cognito-idp.us-east-1.amazonaws.com/us-east-1_q2aZSmcBv/.well-known/openid-configuration`

**Security Features:**

- JWT token validation for all gateway requests
- Client ID allowlist for authorized applications
- Automatic token expiration and refresh handling
- Integration with platform authentication system

## Available Tools

**Important**: When accessing through AgentCore Gateway, all tool names use the `pubmed-target___` prefix:

- `pubmed-target___search_literature_by_topic`
- `pubmed-target___search_drug_literature`
- `pubmed-target___search_biomarker_literature`
- `pubmed-target___search_clinical_trials_literature`

### 1. search_literature_by_topic

Search PubMed literature by research topic or keywords with comprehensive analysis.

**Parameters:**

- `topic` (required): Research topic or keywords to search for
- `limit` (optional): Maximum number of results (1-100, default: 10)
- `years_back` (optional): Number of years back to search (default: 5)

**Use Cases:** General literature research, mechanism discovery, trend analysis

**Example:**

```json
{
    "topic": "cardiotoxicity mechanisms",
    "limit": 15,
    "years_back": 3
}
```

### 2. search_drug_literature

Search for literature specifically about a drug or therapeutic compound with drug-specific analysis.

**Parameters:**

- `drug_name` (required): Name of the drug or compound
- `limit` (optional): Maximum number of results (1-100, default: 20)
- `focus_areas` (optional): Array of focus areas to narrow the search

**Use Cases:** Drug profile analysis, safety assessment, mechanism research

**Example:**

```json
{
    "drug_name": "trastuzumab",
    "limit": 25,
    "focus_areas": ["cardiotoxicity", "mechanism of action", "clinical trials"]
}
```

### 3. search_biomarker_literature

Search for literature about biomarkers and their clinical applications.

**Parameters:**

- `biomarker` (required): Name of the biomarker (gene, protein, etc.)
- `disease_context` (optional): Disease context to focus the search
- `limit` (optional): Maximum number of results (1-100, default: 15)

**Use Cases:** Biomarker validation, diagnostic utility assessment, prognostic analysis

**Example:**

```json
{
    "biomarker": "HER2",
    "disease_context": "breast cancer",
    "limit": 20
}
```

### 4. search_clinical_trials_literature

Search for clinical trial literature and systematic reviews.

**Parameters:**

- `intervention` (required): Therapeutic intervention or treatment
- `condition` (optional): Medical condition or disease context
- `limit` (optional): Maximum number of results (1-100, default: 25)

**Use Cases:** Clinical evidence assessment, trial design insights, regulatory support

**Example:**

```json
{
    "intervention": "trastuzumab",
    "condition": "breast cancer",
    "limit": 30
}
```

## Response Format

### Standard Literature Response

```json
{
    "success": true,
    "topic": "cardiotoxicity mechanisms",
    "search_query": "(cardiotoxicity mechanisms) AND (2021/01/01[PDAT]:2024/01/01[PDAT])",
    "total_results": 15,
    "date_range": {
        "start": "2021-01-01",
        "end": "2024-01-01"
    },
    "articles": [
        {
            "pmid": "12345678",
            "title": "Mechanisms of Drug-Induced Cardiotoxicity...",
            "abstract": "Background: Cardiotoxicity remains a major...",
            "authors": ["Smith J", "Johnson A", "Brown K"],
            "journal": "Journal of Cardiology",
            "publication_year": "2023",
            "publication_month": "06",
            "keywords": ["cardiotoxicity", "mechanisms", "drug safety"],
            "pubmed_url": "https://pubmed.ncbi.nlm.nih.gov/12345678/",
            "agent_summary": {
                "relevance_score": 4.5,
                "research_type": "Basic Research",
                "publication_recency": "Recent",
                "clinical_relevance": "Moderate",
                "key_findings": ["Analysis available in full abstract"]
            }
        }
    ],
    "timestamp": "2024-01-15T10:30:00Z"
}
```

### Drug Literature Analysis Response (Optimized)

```json
{
  "success": true,
  "drug_name": "trastuzumab",
  "focus_areas": ["cardiotoxicity", "mechanism of action"],
  "total_results": 25,
  "drug_analysis": {
    "research_trends": {
      "Clinical Trial": 8,
      "Basic Research": 10,
      "Meta-Analysis/Review": 4,
      "Animal Study": 3
    },
    "total_articles": 25,
    "recent_articles": 12
  },
  "articles": [...],
  "timestamp": "2024-01-15T10:30:00Z"
}
```

## Key Features for Agent Analysis

### Article Processing

Each article includes an `agent_summary` with:

- **relevance_score**: Calculated relevance based on title, abstract, and keywords (0-5 scale)
- **key_findings**: Extracted key findings from the abstract
- **research_type**: Classified research type (Clinical Trial, Basic Research, etc.)
- **clinical_relevance**: Assessed clinical relevance (High, Moderate, Low)
- **publication_recency**: Publication recency assessment (Very Recent, Recent, etc.)

### Simplified Analysis (Optimized)

#### Unified Analysis for All Search Types

- **research_trends**: Distribution of research types (Clinical Trial, Basic Research, Meta-Analysis/Review, Animal Study)
- **total_articles**: Total number of articles found
- **recent_articles**: Count of recent publications (Very Recent or Recent classification)

#### Article-Level Analysis

Each article includes simplified `agent_summary`:

- **relevance_score**: Calculated relevance based on title, abstract, and keywords (0-5 scale)
- **research_type**: Simplified classification (Clinical Trial, Basic Research, Meta-Analysis/Review, Animal Study)
- **publication_recency**: Publication recency assessment (Very Recent, Recent, Moderately Recent, Older)
- **clinical_relevance**: Simplified assessment (Moderate for all articles)
- **key_findings**: Simplified reference to full abstract analysis

## Search Strategies

### Topic-Based Search

```
(topic keywords) AND (date_range[PDAT])
```

### Drug-Specific Search

```
("drug_name"[Title/Abstract]) AND (focus_areas[Title/Abstract]) AND (date_range[PDAT])
```

### Biomarker Search

```
("biomarker"[Title/Abstract] AND ("biomarker"[Title/Abstract] OR "marker"[Title/Abstract])) AND ("disease_context"[Title/Abstract]) AND (date_range[PDAT])
```

### Clinical Trial Search

```
("intervention"[Title/Abstract] AND (clinical trial[Publication Type] OR randomized controlled trial[Publication Type] OR systematic review[Publication Type] OR meta-analysis[Publication Type])) AND ("condition"[Title/Abstract]) AND (date_range[PDAT])
```

## Integration with Target Identification Platform

This tool is designed to work with the 5-agent architecture:

1. **Drug Profile Analysis Agent**: Uses `search_drug_literature` for comprehensive drug profiling
2. **Patient Risk Assessment Agent**: Uses `search_biomarker_literature` for risk factor analysis
3. **Molecular Pathway Mapping Agent**: Uses `search_literature_by_topic` for pathway research
4. **Cardioprotection Target Agent**: Uses `search_literature_by_topic` for protective mechanism research
5. **Drug Design Hypothesis Agent**: Uses `search_clinical_trials_literature` for design validation

## Rate Limiting and Best Practices

### PubMed API Compliance

- **Rate Limit**: 3 requests per second for non-API key users
- **Built-in Delays**: Automatic rate limiting compliance
- **Retry Logic**: Exponential backoff for failed requests
- **Timeout Handling**: 30-second timeout with graceful failure

### Optimization Strategies

- **Batch Processing**: Fetch multiple articles in single requests
- **Intelligent Caching**: Cache frequently accessed literature
- **Query Optimization**: Automatic query refinement for better results
- **Result Filtering**: Focus on most relevant and recent publications

## Error Handling

The tool provides comprehensive error handling:

- **API Failures**: Graceful handling of PubMed API errors
- **Rate Limiting**: Automatic retry with exponential backoff
- **Invalid Queries**: Clear error messages for malformed searches
- **Network Issues**: Timeout handling with detailed error information
- **XML Parsing**: Robust parsing of PubMed XML responses

## Testing

### Local Function Testing

Run the comprehensive test script for local function testing:

```bash
cd lib/stacks/backend/agentcore-tools/pubmed-search
python test_pubmed_tool.py
```

The test script validates:

- All four tool functions
- Parameter-based tool inference
- Error handling scenarios
- Response structure validation
- Integration examples

### Gateway Testing

For testing the deployed gateway with proper tool naming:

```bash
cd lib/stacks/backend/agentcore-tools/pubmed-search/gateway-setup
python test-gateway-secure.py
```

**Note**: The gateway test script uses the correct prefixed tool names (e.g., `pubmed-target___search_literature_by_topic`) as required by the AgentCore Gateway.

## Deployment

### Step 1: Deploy the Lambda Function

Deploy the CDK stack to create the PubMed Lambda function:

```bash
npm run cdk deploy
```

### Step 2: Setup Agentcore Gateway

Add the PubMed tool to your Agentcore Gateway:

```bash
python scripts/setup-agentcore-gateway.py --region us-east-1 --add-pubmed-tool
```

### Step 3: Connect Agents

Use the MCP endpoint to connect your agents:

```
MCP Endpoint: https://<gateway-id>.gateway.<region>.amazonaws.com/mcp
```

## Examples for Different Agent Types

### Drug Profile Analysis Agent

```javascript
// Search for comprehensive drug literature
const drugLiterature = await pubmedApi.search_drug_literature({
    drug_name: "trastuzumab",
    focus_areas: ["cardiotoxicity", "mechanism of action"],
    limit: 25,
});

// Analyze research trends and recent publications
const researchTrends = drugLiterature.drug_analysis.research_trends;
const recentCount = drugLiterature.drug_analysis.recent_articles;
```

### Patient Risk Assessment Agent

```javascript
// Search for biomarker literature
const biomarkerData = await pubmedApi.search_biomarker_literature({
    biomarker: "troponin",
    disease_context: "heart failure",
    limit: 20,
});

// Analyze research trends and recent publications
const researchTrends = biomarkerData.biomarker_analysis.research_trends;
const recentCount = biomarkerData.biomarker_analysis.recent_articles;
```

### Molecular Pathway Mapping Agent

```javascript
// Search for pathway literature
const pathwayLiterature = await pubmedApi.search_literature_by_topic({
    topic: "HER2 signaling pathway",
    years_back: 3,
    limit: 30,
});

// Extract mechanism insights
const mechanismArticles = pathwayLiterature.articles.filter(
    (article) => article.agent_summary.research_type === "Basic Research"
);
```

### Cardioprotection Target Agent

```javascript
// Search for cardioprotective mechanisms
const cardioprotection = await pubmedApi.search_literature_by_topic({
    topic: "cardioprotective mechanisms ErbB4",
    years_back: 5,
    limit: 20,
});

// Identify protective pathways
const protectiveStudies = cardioprotection.articles.filter(
    (article) => article.agent_summary.clinical_relevance === "High"
);
```

### Drug Design Hypothesis Agent

```javascript
// Search for clinical trial evidence
const clinicalEvidence = await pubmedApi.search_clinical_trials_literature({
    intervention: "targeted therapy",
    condition: "breast cancer",
    limit: 35,
});

// Analyze research trends and recent publications
const researchTrends = clinicalEvidence.clinical_trials_analysis.research_trends;
const recentCount = clinicalEvidence.clinical_trials_analysis.recent_articles;
```

## Optimized Features

### Streamlined Relevance Scoring Algorithm

The tool uses an optimized relevance scoring system:

1. **Title Match** (3.0 points): Search term appears in article title
2. **Abstract Match** (2.0 points): Search term appears in abstract
3. **Keyword Match** (1.5 points): Search term matches article keywords
4. **Recency Bonus** (0.5-1.0 points): Recent publications get higher scores

### Simplified Research Type Classification

Streamlined classification based on content analysis:

- **Clinical Trial**: Randomized controlled trials and clinical studies
- **Meta-Analysis/Review**: Systematic reviews and meta-analyses
- **In Vitro Study**: Laboratory and cell culture studies (consolidated into Basic Research)
- **Animal Study**: Preclinical animal model studies
- **Basic Research**: Fundamental research, mechanism studies, and in vitro work

### Simplified Clinical Relevance Assessment

Streamlined assessment system:

- **Moderate**: Standardized assessment for consistent processing across all articles

## Future Enhancements

- **Enhanced Analysis**: Restore advanced analysis features while maintaining performance optimizations
- **Semantic Search**: Integration with biomedical ontologies for enhanced search
- **Citation Analysis**: Network analysis of citation patterns
- **Full-Text Access**: Integration with PMC for full-text analysis
- **Real-time Updates**: WebSocket support for live literature monitoring
- **Advanced NLP**: Enhanced key finding extraction using transformer models

## Optimization Benefits

The optimized PubMed tool provides several key benefits:

- **Improved Performance**: Faster response times through unified search architecture
- **Reduced Complexity**: Simplified codebase for easier maintenance and debugging
- **Consistent Processing**: Unified approach ensures consistent behavior across all search types
- **Essential Functionality**: Focus on core features most important for AI agent workflows
- **Scalability**: Streamlined processing supports higher throughput and concurrent requests

## Changelog

### Version 2.0 - Optimized Architecture (Current)

- **Unified Search Architecture**: Consolidated all search methods into single `_unified_search` method
- **Streamlined Processing**: Simplified article processing with essential metadata extraction
- **Performance Improvements**: Reduced code complexity and optimized response structures
- **Simplified Analysis**: Focus on core analysis features (research trends, publication recency)
- **Enhanced Maintainability**: Cleaner codebase with consistent processing patterns

### Version 1.0 - Initial Implementation

- Comprehensive literature analysis with detailed insights
- Advanced analysis features for drugs, biomarkers, and clinical trials
- Complex processing with extensive metadata extraction
- Verbose implementations with detailed categorization

## Support

For issues or questions about the PubMed Literature Search Tool:

1. Review the test script for usage examples
2. Check the tool schema for parameter specifications
3. Consult the PubMed E-utilities documentation: https://www.ncbi.nlm.nih.gov/books/NBK25501/
