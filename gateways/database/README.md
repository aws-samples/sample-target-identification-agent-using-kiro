# Database Gateway

Unified gateway providing access to 36 biomedical databases through a single AgentCore Gateway endpoint, including comprehensive patent search and literature search capabilities.

📚 **Quick Links**: [Quick Start](QUICKSTART.md) | [Deployment Guide](DEPLOYMENT.md) | [Security Configuration](#security-configuration)

---

## ✅ SECURITY: SSM Parameter Store

This gateway uses **AWS Systems Manager Parameter Store** with KMS encryption for secure API key management. 

**Quick Setup**:
```bash
# .env file is already configured - just deploy!
cdk deploy AgentcoreDatabaseGateway
```

CDK automatically reads the USPTO API key from `.env` and creates the encrypted SSM parameter. See [QUICKSTART.md](QUICKSTART.md) for details.

---

## Overview

The Database Gateway consolidates access to comprehensive biomedical data sources including protein databases, genomic databases, clinical databases, patent databases, and more. All tools follow consistent patterns for natural language queries and structured searches.

## Available Tools

### Protein & Structure Databases
- `query_uniprot` - UniProt protein database
- `query_alphafold` - AlphaFold protein structure predictions
- `query_interpro` - InterPro protein domains and families
- `query_pdb` - RCSB Protein Data Bank
- `query_pdb_identifiers` - PDB detailed data retrieval
- `query_stringdb` - STRING protein interaction database

### Genomic & Variant Databases
- `query_ensembl` - Ensembl genome browser
- `query_ucsc` - UCSC Genome Browser
- `query_clinvar` - ClinVar genetic variants
- `query_dbsnp` - dbSNP genetic variants
- `query_gnomad` - gnomAD population genetics
- `query_gwas_catalog` - GWAS Catalog

### Pathway & Interaction Databases
- `query_kegg` - KEGG pathways
- `query_reactome` - Reactome pathways
- `query_opentarget` - Open Targets drug targets

### Clinical & Drug Databases
- `query_clinicaltrials` - ClinicalTrials.gov
- `query_openfda` - OpenFDA drug and device data
- `query_chembl` - ChEMBL bioactivity database
- `query_gtopdb` - Guide to PHARMACOLOGY

### Patent & Literature Databases
- **`query_uspto`** - USPTO patent search with flexible search parameters (drug name, inventor, assignee, date range)
- **`query_pubmed`** - PubMed literature search for biomedical research articles (topic, drug, biomarker, clinical trials)

### Drug Safety & Adverse Events
- **`query_faers`** - FDA FAERS adverse event database for drug safety analysis (adverse events, safety profiles, risk factors, comparisons, timelines)

### Expression & Omics Databases
- `query_geo` - Gene Expression Omnibus
- `query_pride` - PRIDE proteomics database
- `query_synapse` - Synapse biomedical datasets

### Regulatory & Epigenetic Databases
- `query_regulomedb` - RegulomeDB regulatory elements
- `query_jaspar` - JASPAR transcription factor binding
- `query_remap` - ReMap regulatory elements
- `region_to_ccre_screen` - ENCODE cCREs
- `get_genes_near_ccre` - Genes near cCREs

### Other Specialized Databases
- `query_cbioportal` - cBioPortal cancer genomics
- `query_monarch` - Monarch Initiative
- `query_iucn` - IUCN Red List
- `query_paleobiology` - Paleobiology Database
- `query_worms` - World Register of Marine Species
- `query_mpd` - Mouse Phenome Database
- `query_emdb` - Electron Microscopy Data Bank
- `blast_sequence` - NCBI BLAST sequence identification

## PubMed Literature Search Tool

### Overview

The `query_pubmed` tool provides comprehensive access to PubMed's biomedical literature database. It supports multiple search types including topic searches, drug-specific literature, biomarker research, and clinical trial publications. The tool intelligently routes queries based on provided parameters and returns articles with agent-friendly summaries including relevance scores and research type classification.

### Parameters

All parameters are optional - provide at least one:

| Parameter | Type | Description |
|-----------|------|-------------|
| `prompt` | string | Natural language query for literature search |
| `topic` | string | Research topic (e.g., "HER2 signaling", "cardiotoxicity") |
| `drug_name` | string | Drug or compound name for drug-specific literature |
| `biomarker` | string | Biomarker name for biomarker literature |
| `intervention` | string | Intervention/treatment for clinical trial literature |
| `focus_areas` | array | List of focus areas for drug searches (e.g., ["toxicity", "mechanism"]) |
| `disease_context` | string | Disease context for biomarker searches |
| `condition` | string | Condition for clinical trial searches |
| `limit` | integer | Maximum results (default: 20, max: 100) |
| `years_back` | integer | Years to look back for publications (default: 5) |

### Example Queries

#### Topic Search
```python
query_pubmed(topic="HER2 signaling", limit=10)
```

#### Drug Literature Search
```python
query_pubmed(
    drug_name="trastuzumab",
    focus_areas=["toxicity", "mechanism of action"],
    limit=20
)
```

#### Biomarker Research
```python
query_pubmed(
    biomarker="HER2",
    disease_context="breast cancer",
    limit=15
)
```

#### Clinical Trial Literature
```python
query_pubmed(
    intervention="pembrolizumab",
    condition="melanoma",
    limit=25
)
```

#### Natural Language Query
```python
query_pubmed(prompt="Find literature on HER2 cardiotoxicity mechanisms")
```

### Response Format

The tool returns structured article data optimized for minimal response size:

```json
{
  "success": true,
  "tool_name": "query_pubmed",
  "search_type": "drug",
  "search_term": "trastuzumab",
  "total_results": 18,
  "articles": [
    {
      "pmid": "12345678",
      "title": "Cardiotoxicity mechanisms of trastuzumab",
      "abstract": "This study investigates the molecular mechanisms underlying trastuzumab-induced cardiotoxicity in breast cancer patients. We analyzed cardiac...",
      "first_author": "Smith",
      "year": "2023",
      "url": "https://pubmed.ncbi.nlm.nih.gov/12345678/",
      "relevance": 5.0,
      "type": "Clinical Trial"
    }
  ],
  "agent_summary": {
    "total_articles": 18,
    "search_term": "trastuzumab",
    "search_type": "drug",
    "research_trends": {
      "Clinical Trial": 8,
      "Meta-Analysis/Review": 4,
      "Basic Research": 6
    },
    "recent_articles": 12
  }
}
```

**Performance Optimizations**: To minimize response size and reduce latency:
- Abstracts are truncated to 500 characters (with "..." indicator for truncated content)
- Only first author's last name is included per article
- Journal information is excluded (available via PubMed URL)
- Keywords are excluded (available via PubMed URL)
- Simplified field names: `url` instead of `pubmed_url`, `year` instead of `publication_year`, `relevance` instead of nested `agent_summary.relevance_score`, `type` instead of `agent_summary.research_type`
- Full article details can be accessed via the provided `url` link

## FDA FAERS Adverse Event Search Tool

### Overview

The `query_faers` tool provides comprehensive access to the FDA Adverse Event Reporting System (FAERS) database for drug safety analysis. It supports multiple search types including adverse event searches, comprehensive safety profiles, patient risk factor analysis, comparative drug safety analysis, and temporal trend analysis. The tool intelligently routes queries based on provided parameters and returns structured safety data with agent-friendly summaries.

### Parameters

All parameters are optional - provide at least one:

| Parameter | Type | Description |
|-----------|------|-------------|
| `prompt` | string | Natural language query for FAERS search |
| `drug_name` | string | Single drug name for adverse event search or safety profile |
| `drug_names` | array | List of 2-5 drug names for comparative analysis |
| `adverse_event` | string | Specific adverse event for patient risk factor analysis |
| `date_range` | object | Date range filter {"start": "YYYY-MM-DD", "end": "YYYY-MM-DD"} |
| `severity_filter` | string | Filter by severity ("all", "serious", "fatal") - default: "all" |
| `age_group` | string | Filter by age group ("all", "pediatric", "adult", "elderly") - default: "all" |
| `limit` | integer | Maximum results (default: 50, max: 200) |
| `comparison_period` | string | Time period for comparisons ("1year", "2years", "5years", "all") - default: "2years" |
| `include_demographics` | boolean | Include demographic breakdown in results - default: true |
| `time_granularity` | string | Time granularity for timeline ("quarter", "year") - default: "quarter" |
| `event_types` | array | Specific adverse event types for timeline analysis |

### Example Queries

#### Adverse Event Search
```python
query_faers(drug_name="trastuzumab", limit=50)
```

#### Comprehensive Safety Profile
```python
query_faers(
    drug_name="trastuzumab",
    include_demographics=True,
    severity_filter="serious"
)
```

#### Patient Risk Factor Analysis
```python
query_faers(
    adverse_event="cardiotoxicity",
    drug_name="trastuzumab",
    age_group="elderly"
)
```

#### Comparative Drug Safety Analysis
```python
query_faers(
    drug_names=["aspirin", "ibuprofen", "naproxen"],
    comparison_period="2years"
)
```

#### Adverse Event Timeline
```python
query_faers(
    drug_name="trastuzumab",
    time_granularity="quarter",
    event_types=["cardiotoxicity", "heart failure"]
)
```

#### Natural Language Query
```python
query_faers(prompt="Find adverse events for trastuzumab in elderly patients")
```

### Response Format

The tool returns structured adverse event data with agent-friendly summaries:

```json
{
  "success": true,
  "operation_type": "adverse_events",
  "drug_name": "trastuzumab",
  "total_results": 245,
  "top_adverse_events": [
    {
      "event": "Cardiotoxicity",
      "count": 89
    },
    {
      "event": "Heart failure",
      "count": 67
    }
  ],
  "agent_summary": {
    "total_reports": 245,
    "unique_events": 42,
    "most_common": "Cardiotoxicity"
  },
  "timestamp": "2025-01-09T10:30:00Z"
}
```

### Intelligent Operation Routing

The tool automatically determines the appropriate operation based on parameters:

- **Single `drug_name`** → Adverse event search or safety profile (based on `include_demographics`)
- **Multiple `drug_names` (2-5)** → Comparative safety profile analysis
- **`adverse_event` specified** → Patient risk factor analysis
- **`time_granularity` or `event_types`** → Adverse event timeline analysis

### Safety Profile Response

When requesting a comprehensive safety profile (`include_demographics=True`):

```json
{
  "success": true,
  "operation_type": "safety_profile",
  "drug_name": "trastuzumab",
  "total_reports": 245,
  "top_adverse_events": [...],
  "severity_distribution": {
    "serious": 156,
    "non_serious": 89,
    "fatal": 12
  },
  "demographics": {
    "age_groups": {...},
    "gender_distribution": {...}
  },
  "temporal_trends": {
    "trend": "stable"
  },
  "timestamp": "2025-01-09T10:30:00Z"
}
```

### Comparative Analysis Response

When comparing multiple drugs:

```json
{
  "success": true,
  "operation_type": "compare_safety_profiles",
  "drug_names": ["aspirin", "ibuprofen"],
  "comparison_period": "2years",
  "profiles": {
    "aspirin": {...},
    "ibuprofen": {...}
  },
  "comparative_analysis": {
    "total_drugs_analyzed": 2,
    "comparative_metrics": [...]
  },
  "timestamp": "2025-01-09T10:30:00Z"
}
```

## USPTO Patent Search Tool

### Overview

The `query_uspto` tool provides flexible access to the USPTO patent database for pharmaceutical research and intellectual property analysis.

### Parameters

All parameters are optional - provide at least one:

| Parameter | Type | Description |
|-----------|------|-------------|
| `prompt` | string | Natural language query about patents |
| `search_query` | string | General search query (e.g., "aspirin", "CRISPR") |
| `drug_name` | string | Specific drug or compound name |
| `inventor_name` | string | Inventor name for tracking portfolios |
| `assignee_name` | string | Company/assignee name for competitive intelligence |
| `start_date` | string | Start date for filing range (YYYY-MM-DD) |
| `end_date` | string | End date for filing range (YYYY-MM-DD) |
| `filing_days_in_past` | integer | Filter to patents filed within last N days |
| `limit` | integer | Maximum results (default: 25, max: 100) |

### Example Queries

#### Drug Search
```python
query_uspto(drug_name="aspirin", limit=10)
```

#### Inventor Search
```python
query_uspto(inventor_name="Smith", limit=5)
```

#### Company/Assignee Search
```python
query_uspto(assignee_name="Pfizer", limit=20)
```

#### Date Range Search
```python
query_uspto(
    search_query="cancer treatment",
    start_date="2023-01-01",
    end_date="2023-12-31"
)
```

#### Recent Patents
```python
query_uspto(search_query="CRISPR", filing_days_in_past=90)
```

#### Natural Language Query
```python
query_uspto(prompt="Find recent patents for monoclonal antibodies filed by Genentech")
```

### Response Format

The tool returns structured patent data with agent-friendly summaries:

```json
{
  "success": true,
  "tool_name": "query_uspto",
  "total_results": 15,
  "results": [
    {
      "application_number": "16/123456",
      "title": "Novel Cancer Treatment Method",
      "inventors": ["John Smith", "Jane Doe"],
      "assignees": ["Pharma Corp"],
      "filing_date": "2023-06-15",
      "status": "Published",
      "classification_codes": ["A61K", "A61P"],
      "relevance_score": 8.5,
      "agent_insights": {
        "technology_area": "Pharmaceutical Preparations",
        "innovation_level": "Significant",
        "commercial_potential": "High"
      }
    }
  ],
  "agent_summary": {
    "total_patents": 15,
    "search_query": "cancer treatment",
    "top_technology_areas": ["Pharmaceutical Preparations", "Therapeutic Activity"],
    "top_assignees": ["Pharma Corp", "Biotech Inc"],
    "average_relevance_score": 7.2
  },
  "insights": [
    "Found 15 patents for general search: cancer treatment",
    "Most common technology area: Pharmaceutical Preparations (8 patents)",
    "Found 5 recent patents (2023-2024)"
  ],
  "recommendations": [
    "Review the most relevant patents for competitive intelligence",
    "Monitor recent patent activity for emerging trends"
  ]
}
```

## Common Usage Patterns

### Natural Language Queries

Most tools support natural language queries via the `prompt` parameter:

```python
query_uniprot(prompt="Find information about human insulin protein")
query_chembl(prompt="Find compounds similar to aspirin")
query_uspto(prompt="Find patents for CRISPR gene editing")
query_pubmed(prompt="Find literature on HER2 cardiotoxicity")
query_faers(prompt="Find adverse events for trastuzumab")
```

### Direct Endpoint Access

Many tools support direct API endpoint access for precise queries:

```python
query_uniprot(endpoint="https://rest.uniprot.org/uniprotkb/P01308")
query_ensembl(endpoint="lookup/symbol/human/BRCA2")
```

### Combining Parameters

Tools support combining multiple parameters for refined searches:

```python
query_uspto(
    drug_name="trastuzumab",
    start_date="2020-01-01",
    end_date="2024-12-31",
    limit=50
)

query_faers(
    drug_name="trastuzumab",
    severity_filter="serious",
    age_group="elderly",
    limit=100
)
```

## Configuration

### Environment Variables

- `LOG_LEVEL` - Logging level (default: INFO)
- `USPTO_API_KEY_PARAM` - SSM Parameter Store path for USPTO API key (default: /gateways/database-gateway/api-keys/uspto)
- `USPTO_API_BASE_URL` - USPTO API base URL
- `PUBMED_API_BASE_URL` - PubMed E-utilities API base URL (default: https://eutils.ncbi.nlm.nih.gov/entrez/eutils)
- `OPENFDA_API_BASE_URL` - OpenFDA API base URL (default: https://api.fda.gov)
- `REQUEST_TIMEOUT` - API request timeout in seconds (default: 30)
- `MAX_RETRIES` - Maximum retry attempts for failed requests (default: 3)

### Security Configuration

✅ **SECURE CONFIGURATION: SSM Parameter Store**

The Database Gateway uses **AWS Systems Manager Parameter Store** with KMS encryption for secure API key management. The USPTO API key is stored as a SecureString parameter and retrieved at runtime by the Lambda function.

**Zero-Config Deployment**:

The `.env` file is already configured with the USPTO API key. CDK automatically reads it during deployment:

```bash
# Just deploy - no configuration needed!
cdk deploy AgentcoreDatabaseGateway
```

CDK will:
1. Read `USPTO_API_KEY` from `.env` file (via dotenv)
2. Create encrypted SSM parameter: `/gateways/database-gateway/api-keys/uspto`
3. Configure Lambda with secure access (IAM permissions for SSM and KMS)

**Note**: The `.env` file is committed for POC purposes. For production deployments, use environment-specific configuration or AWS Secrets Manager.

**How It Works**:

1. CDK stack reads `USPTO_API_KEY` from `.env` and creates SSM SecureString parameter
2. Lambda function has IAM permissions to read SSM parameters and decrypt with KMS
3. At runtime, Lambda retrieves the API key from SSM Parameter Store using `ssm_helper.py`
4. API key is cached in memory (via `@lru_cache`) to minimize SSM API calls
5. All log outputs automatically redact credential values

**Updating the API Key**:

If you need to change the API key after deployment:

```bash
# Option 1: Update .env and redeploy
echo "USPTO_API_KEY=new_api_key" > .env
cdk deploy AgentcoreDatabaseGateway

# Option 2: Update SSM directly (no redeployment needed)
aws ssm put-parameter \
  --name /gateways/database-gateway/api-keys/uspto \
  --value "new_api_key" \
  --type SecureString \
  --overwrite
```

**Troubleshooting**:

If you encounter errors:

- **"Parameter not found"**: Verify SSM parameter exists: `aws ssm get-parameter --name /gateways/database-gateway/api-keys/uspto --with-decryption`
- **"Access denied"**: Verify Lambda execution role has `ssm:GetParameter` and `kms:Decrypt` permissions
- **"Decryption failed"**: Ensure Lambda role can decrypt using the KMS key

**Security Best Practices**:
- ✅ API keys stored encrypted with KMS
- ✅ No hardcoded credentials in code
- ✅ Credentials retrieved at runtime
- ✅ Automatic credential redaction in logs
- ✅ Support for credential rotation without code changes
- ✅ Least-privilege IAM policies (scoped to specific parameter paths)

### AWS Resources

- **Lambda Function**: `mcp-server-database-gateway`
- **Memory**: 1024 MB
- **Timeout**: 5 minutes
- **Runtime**: Python 3.11

## Architecture

```
AI Agents → AgentCore Gateway → Database Gateway Lambda → External APIs
                                                        ├─→ UniProt
                                                        ├─→ ChEMBL
                                                        ├─→ USPTO
                                                        ├─→ PubMed
                                                        ├─→ OpenFDA (FAERS)
                                                        ├─→ ClinicalTrials.gov
                                                        └─→ 30+ other databases
```

## Error Handling

All tools return structured error responses:

```json
{
  "success": false,
  "error": "Error description",
  "suggestion": "Helpful suggestion for resolution"
}
```

## Rate Limiting

- Tools implement client-side rate limiting
- Exponential backoff for rate-limited responses
- Maximum 3 retry attempts for transient failures

## Testing

The gateway includes comprehensive testing:
- Unit tests for individual database functions
- Integration tests for end-to-end workflows
- Property-based tests for correctness validation

## Deployment

Deploy using AWS CDK:

```bash
cdk deploy DatabaseGatewayStack
```

## Support

For issues or questions:
1. Check tool-specific documentation
2. Review error messages and suggestions
3. Verify API keys and configuration
4. Check external API service status

---

**Total Tools**: 36
**Last Updated**: January 2025
**Status**: Production Ready

## Recent Updates

### January 2025 - PubMed Integration
- Added `query_pubmed` tool for comprehensive biomedical literature search
- Supports multiple search types: topic, drug, biomarker, and clinical trial searches
- Includes agent-friendly summaries with relevance scores and research type classification
- Integrated into unified Database Gateway alongside 35 other biomedical databases
- No additional dependencies required (uses existing requests library and xml.etree from stdlib)
- **Performance Optimization**: Response size reduction through:
  - Abstract truncation to 500 characters for optimal balance of detail and size
  - Only first author's last name included (down from 2 full names)
  - Journal information excluded (available via PubMed URL)
  - Keywords excluded (available via PubMed URL)
  - Simplified field names for reduced JSON payload size
  - Result: Significant reduction in response size while preserving essential context
