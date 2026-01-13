# FDA Drug Search Tool

## Overview

The FDA Drug Search Tool is a comprehensive Lambda-based service that provides intelligent access to the FDA drugs@fda database. It's designed specifically for AI agents and pharmaceutical researchers to query drug approval information, regulatory data, and comprehensive drug profiles.

## Features

- **Advanced Search Capabilities**: Support for complex queries using FDA's search syntax
- **Intelligent Data Processing**: Enhanced response format optimized for AI agent consumption
- **Comprehensive Error Handling**: Robust error handling with detailed logging
- **Rate Limiting Protection**: Built-in timeout and request management
- **Multiple Access Methods**: Both GET and POST endpoints for flexibility
- **Structured Responses**: Processed data with extracted key information

## API Endpoints

### POST /fda/search

Search drugs using JSON body parameters for complex queries.

**Request Body:**

```json
{
    "search": "products.brand_name:\"Herceptin\"",
    "limit": 10,
    "skip": 0,
    "count": null,
    "sort": "submissions.submission_status_date:desc"
}
```

**Response:**

```json
{
  "success": true,
  "data": {
    "results": [
      {
        "application_number": "BLA125084",
        "sponsor_name": "Genentech Inc",
        "products": [...],
        "submissions": [...],
        "processed_info": {
          "product_count": 3,
          "active_ingredients": ["trastuzumab"],
          "dosage_forms": ["injection"],
          "routes": ["intravenous"],
          "submission_count": 15,
          "approval_dates": ["1998-09-25", "2006-02-25"],
          "application_number": "BLA125084",
          "sponsor": "Genentech Inc"
        }
      }
    ],
    "processed": true
  },
  "query_params": {...},
  "timestamp": "2024-01-15T10:30:00.000Z"
}
```

### GET /fda/search

Search drugs using query parameters for simple queries.

**Query Parameters:**

- `search` - Search query string
- `limit` - Number of results (max 100, default 10)
- `skip` - Number of results to skip for pagination
- `count` - Field to count by instead of returning records
- `sort` - Field to sort by with direction (field:asc or field:desc)

**Example:**

```
GET /fda/search?search=sponsor_name:Genentech&limit=5&sort=submissions.submission_status_date:desc
```

### GET /fda/help

Returns comprehensive API documentation, search syntax examples, and common use cases.

## Search Syntax

### Basic Syntax

| Type        | Syntax                            | Example                                                         |
| ----------- | --------------------------------- | --------------------------------------------------------------- |
| Exact Match | `field:"exact value"`             | `products.brand_name:"Herceptin"`                               |
| Wildcard    | `field:value*`                    | `sponsor_name:Genentech*`                                       |
| Range       | `field:[min TO max]`              | `submissions.submission_status_date:[2020-01-01 TO 2024-12-31]` |
| Boolean AND | `field1:value1 AND field2:value2` | `sponsor_name:Genentech AND products.dosage_form:injection`     |
| Boolean OR  | `field1:value1 OR field2:value2`  | `products.route:oral OR products.route:intravenous`             |
| Negation    | `NOT field:value`                 | `NOT products.route:oral`                                       |

### Common Search Fields

#### Application Information

- `application_number` - FDA application number (e.g., "NDA021743", "BLA125084")
- `sponsor_name` - Drug sponsor/manufacturer name

#### Product Information

- `products.brand_name` - Brand/trade name
- `products.generic_name` - Generic name
- `products.active_ingredients.name` - Active ingredient name
- `products.dosage_form` - Dosage form (tablet, injection, capsule, etc.)
- `products.route` - Route of administration (oral, intravenous, etc.)
- `products.marketing_status` - Marketing status

#### Submission Information

- `submissions.submission_type` - Type of submission (ORIG, SUPPL, etc.)
- `submissions.submission_status` - Approval status (AP, CR, etc.)
- `submissions.submission_status_date` - Approval/submission date
- `submissions.review_priority` - Review priority (Standard, Priority)

## Search Examples

### Search by Brand Name

```json
{
    "search": "products.brand_name:\"Herceptin\""
}
```

### Search by Active Ingredient

```json
{
    "search": "products.active_ingredients.name:trastuzumab"
}
```

### Search by Sponsor

```json
{
    "search": "sponsor_name:Genentech"
}
```

### Search Recent Approvals

```json
{
    "search": "submissions.submission_status_date:[2020-01-01 TO 2024-12-31]",
    "sort": "submissions.submission_status_date:desc",
    "limit": 20
}
```

### Complex Boolean Search

```json
{
    "search": "sponsor_name:Genentech AND products.dosage_form:injection AND submissions.submission_status:AP"
}
```

### Count Aggregation

```json
{
    "search": "submissions.submission_status_date:[2023-01-01 TO 2023-12-31]",
    "count": "sponsor_name"
}
```

## Data Processing Features

The tool enhances raw FDA API responses with processed information for easier consumption:

### Processed Information Fields

- `product_count` - Number of products for the application
- `active_ingredients` - List of unique active ingredients
- `dosage_forms` - List of unique dosage forms
- `routes` - List of unique routes of administration
- `submission_count` - Number of submissions
- `approval_dates` - Sorted list of approval dates
- `submission_types` - List of unique submission types
- `application_number` - Application number for easy reference
- `sponsor` - Sponsor name for easy reference

### Benefits for AI Agents

1. **Structured Data**: Key information extracted and organized
2. **Reduced Complexity**: Simplified access to important fields
3. **Enhanced Searchability**: Additional metadata for filtering
4. **Consistent Format**: Standardized response structure
5. **Error Resilience**: Graceful handling of missing or malformed data

## Error Handling

The tool provides comprehensive error handling:

### HTTP Status Codes

- `200` - Success
- `400` - Bad Request (invalid parameters)
- `500` - Internal Server Error (API failures, processing errors)

### Error Response Format

```json
{
    "success": false,
    "error": "FDA API request failed: Connection timeout",
    "timestamp": "2024-01-15T10:30:00.000Z"
}
```

### Common Error Scenarios

- Invalid search syntax
- FDA API rate limiting
- Network timeouts
- Malformed request parameters
- Missing required fields

## Performance Considerations

### Rate Limiting

- Built-in 30-second timeout for FDA API requests
- Automatic retry logic for transient failures
- Request queuing to prevent overwhelming the FDA API

### Optimization Features

- Efficient data processing with minimal memory usage
- Streaming JSON parsing for large responses
- Selective field extraction to reduce response size
- Caching-friendly response format

## Integration Examples

### Python Integration

```python
import requests

# Search for Herceptin
response = requests.post(
    "https://your-api-gateway-url/fda/search",
    headers={
        "Authorization": "Bearer YOUR_TOKEN",
        "Content-Type": "application/json"
    },
    json={
        "search": "products.brand_name:\"Herceptin\"",
        "limit": 5
    }
)

data = response.json()
if data["success"]:
    for result in data["data"]["results"]:
        print(f"Drug: {result['processed_info']['sponsor']}")
        print(f"Active Ingredients: {result['processed_info']['active_ingredients']}")
```

### JavaScript Integration

```javascript
const searchFDADrugs = async (query) => {
    const response = await fetch("https://your-api-gateway-url/fda/search", {
        method: "POST",
        headers: {
            Authorization: `Bearer ${token}`,
            "Content-Type": "application/json",
        },
        body: JSON.stringify({
            search: query,
            limit: 10,
        }),
    });

    const data = await response.json();
    return data;
};

// Usage
const results = await searchFDADrugs('products.brand_name:"Herceptin"');
```

### cURL Examples

```bash
# Simple search
curl -X GET "https://your-api-gateway-url/fda/search?search=sponsor_name:Genentech&limit=5" \
  -H "Authorization: Bearer YOUR_TOKEN"

# Complex search with POST
curl -X POST "https://your-api-gateway-url/fda/search" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "search": "sponsor_name:Genentech AND products.dosage_form:injection",
    "limit": 10,
    "sort": "submissions.submission_status_date:desc"
  }'
```

## Deployment

The FDA Drug Search Tool is deployed as an AWS Lambda function with the following configuration:

### Dependencies

- `aws-lambda-powertools[all]==3.2.0` - AWS Lambda utilities and observability
- `requests==2.32.3` - HTTP client for FDA API calls

### Environment Variables

- `ALLOWED_ORIGINS` - JSON array of allowed CORS origins

### AWS Resources

- **Lambda Function**: Python 3.9 runtime with 1024MB memory
- **API Gateway**: RESTful endpoints with CORS and authentication
- **CloudWatch Logs**: Comprehensive logging and monitoring
- **IAM Roles**: Minimal permissions for Lambda execution

### Monitoring

- CloudWatch metrics for request count, duration, and errors
- Structured logging with correlation IDs
- Error tracking and alerting
- Performance monitoring and optimization

## Security

### Authentication

- AWS Cognito integration for user authentication
- JWT token validation for all requests
- Role-based access control

### Data Protection

- HTTPS-only communication
- No sensitive data logging
- Secure credential management
- CORS protection with allowed origins

### Compliance

- HIPAA-compliant logging practices
- No PII data storage
- Audit trail for all API requests
- Secure data transmission

## Troubleshooting

### Common Issues

1. **Authentication Errors**
    - Verify JWT token is valid and not expired
    - Check Cognito user pool configuration
    - Ensure proper Authorization header format

2. **Search Syntax Errors**
    - Validate search query syntax
    - Check field names against FDA documentation
    - Use exact field names (case-sensitive)

3. **Rate Limiting**
    - FDA API has rate limits
    - Implement exponential backoff
    - Consider caching frequently accessed data

4. **Timeout Issues**
    - Large result sets may timeout
    - Use pagination with `skip` and `limit`
    - Implement client-side timeout handling

### Debug Mode

Enable debug logging by setting log level to DEBUG in CloudWatch Logs to see detailed request/response information.

## Future Enhancements

- **Caching Layer**: Redis/ElastiCache for frequently accessed data
- **Batch Processing**: Support for multiple simultaneous searches
- **Advanced Analytics**: Statistical analysis of search patterns
- **Real-time Updates**: WebSocket support for live data updates
- **Enhanced AI Integration**: Specialized endpoints for AI agent workflows# FDA Drug Search Tool for Amazon Bedrock Agentcore Gateway

## Overview

The FDA Drug Search Tool is designed for Amazon Bedrock Agentcore Gateway, providing AI agents with comprehensive access to the FDA's drugs@fda API through the Model Context Protocol (MCP). This tool enables agents to search for drug approval information, regulatory data, and detailed drug profiles to support drug discovery and safety assessment workflows.

## Key Implementation Note

This tool implements the **correct Agentcore Gateway architecture** using:

- **Lambda functions with tool schemas** (not REST APIs)
- **MCP-compatible endpoints** through Agentcore Gateway
- **Agent-optimized data structures** with `agent_summary` fields

The architecture follows: `Agent → Agentcore Gateway (MCP) → Lambda Function → FDA API → Processed Results`

## Architecture

The tool is implemented as:

- **Lambda Function**: Core FDA API integration and data processing
- **Tool Schema**: JSON schema defining the available tools and their parameters
- **Agentcore Gateway Target**: MCP-compatible endpoint for agent access

## Features

- **MCP-Compatible Tools**: Four specialized tools accessible through Agentcore Gateway
- **Agent-Optimized Responses**: Structured data with `agent_summary` fields for easier consumption
- **Comprehensive Drug Search**: Search by brand name, generic name, active ingredients, sponsor
- **Risk Analysis**: Built-in cardiotoxicity risk assessment and categorization
- **Portfolio Analysis**: Sponsor-level drug portfolio analysis with therapeutic area insights
- **Regulatory Timeline**: Detailed FDA approval history and submission tracking

## Available Tools

**Important**: When accessing through AgentCore Gateway, all tool names use the `fda-target___` prefix:

- `fda-target___search_drugs_by_name`
- `fda-target___search_drugs_by_sponsor`
- `fda-target___search_cardiotoxic_drugs`
- `fda-target___get_drug_approval_history`

### 1. search_drugs_by_name

Search FDA database for drugs by brand name, generic name, or active ingredient.

**Parameters:**

- `drug_name` (required): Name of the drug to search for
- `limit` (optional): Maximum number of results (1-100, default: 10)

**Use Cases:** Drug profile analysis, mechanism research, safety assessment

### 2. search_drugs_by_sponsor

Search FDA database for all drugs from a specific pharmaceutical sponsor/manufacturer.

**Parameters:**

- `sponsor_name` (required): Name of the pharmaceutical sponsor
- `limit` (optional): Maximum number of drugs to return (1-100, default: 20)

**Use Cases:** Competitive intelligence, portfolio analysis, market research

### 3. search_cardiotoxic_drugs

Search FDA database for drugs with known cardiotoxicity concerns.

**Parameters:**

- `limit` (optional): Maximum number of drugs to return (1-100, default: 50)

**Use Cases:** Safety assessment, risk analysis, patient stratification

### 4. get_drug_approval_history

Get detailed FDA approval history and regulatory timeline for a specific drug application.

**Parameters:**

- `application_number` (required): FDA application number (e.g., "NDA021743")

**Use Cases:** Regulatory research, timeline analysis, compliance assessment

## Search Syntax

### Basic Searches

```
products.brand_name:"Herceptin"                    # Exact brand name
products.active_ingredients.name:trastuzumab       # Active ingredient
sponsor_name:Genentech                             # Sponsor company
application_number:NDA021743                       # Application number
```

### Advanced Searches

```
# Boolean operators
products.active_ingredients.name:trastuzumab AND sponsor_name:Genentech

# Wildcards
products.active_ingredients.name:*mab              # All monoclonal antibodies

# Date ranges
submissions.submission_status_date:[2020-01-01 TO 2024-12-31]

# Negation
NOT products.dosage_form:"INJECTION"

# Multiple values
products.active_ingredients.name:(trastuzumab OR bevacizumab OR rituximab)
```

## Common Use Cases for Agents

### 1. Drug Profile Analysis Agent

```json
{
    "search": "products.brand_name:\"Herceptin\"",
    "limit": 5
}
```

**Purpose**: Get comprehensive drug information including mechanism, approvals, and formulations.

### 2. Patient Risk Assessment Agent

```json
{
    "search": "products.active_ingredients.name:(trastuzumab OR doxorubicin OR sunitinib)",
    "limit": 20,
    "sort": "submissions.submission_status_date:desc"
}
```

**Purpose**: Find drugs with known cardiotoxicity for risk analysis.

### 3. Competitive Analysis

```json
{
    "search": "sponsor_name:Genentech AND submissions.submission_status:\"Approved\"",
    "limit": 50
}
```

**Purpose**: Analyze sponsor's approved drug portfolio.

### 4. Recent Approvals Monitoring

```json
{
    "search": "submissions.submission_status_date:[2023-01-01 TO 2024-12-31] AND submissions.submission_status:\"Approved\"",
    "sort": "submissions.submission_status_date:desc",
    "limit": 25
}
```

**Purpose**: Track recent drug approvals for market intelligence.

### 5. Dosage Form Analysis

```json
{
    "count": "products.dosage_form",
    "search": "products.active_ingredients.name:*mab"
}
```

**Purpose**: Get statistical breakdown of dosage forms for monoclonal antibodies.

## Response Format

### Standard Search Response

```json
{
  "success": true,
  "data": {
    "results": [
      {
        "application_number": "NDA021743",
        "sponsor_name": "Genentech, Inc.",
        "products": [...],
        "submissions": [...],
        "processed_info": {
          "product_count": 3,
          "active_ingredients": ["trastuzumab"],
          "dosage_forms": ["INJECTION"],
          "routes": ["INTRAVENOUS"],
          "submission_count": 15,
          "approval_dates": ["2006-02-25", "2010-06-30"],
          "submission_types": ["ORIG", "SUPPL"],
          "application_number": "NDA021743",
          "sponsor": "Genentech, Inc."
        }
      }
    ],
    "meta": {
      "disclaimer": "FDA API disclaimer...",
      "terms": "https://open.fda.gov/terms/",
      "license": "https://open.fda.gov/license/",
      "last_updated": "2024-01-15",
      "results": {
        "skip": 0,
        "limit": 10,
        "total": 1
      }
    }
  },
  "query_params": {
    "search": "products.brand_name:\"Herceptin\"",
    "limit": 10
  },
  "timestamp": "2024-01-15T10:30:00Z"
}
```

### Count Response

```json
{
    "success": true,
    "data": {
        "results": [
            {
                "term": "Genentech, Inc.",
                "count": 45
            },
            {
                "term": "Pfizer Inc",
                "count": 38
            }
        ]
    }
}
```

## Key Fields for Agent Analysis

### Drug Identification

- `application_number`: Unique FDA application identifier
- `sponsor_name`: Company that submitted the application
- `products[].brand_name`: Commercial brand name
- `products[].generic_name`: Generic drug name
- `products[].active_ingredients[].name`: Active pharmaceutical ingredient

### Regulatory Information

- `submissions[].submission_type`: Type of submission (ORIG, SUPPL, etc.)
- `submissions[].submission_status`: Current status (Approved, Pending, etc.)
- `submissions[].submission_status_date`: Date of status change
- `submissions[].review_priority`: Priority review designation

### Product Details

- `products[].dosage_form`: Formulation type (TABLET, INJECTION, etc.)
- `products[].route[]`: Administration route (ORAL, INTRAVENOUS, etc.)
- `products[].marketing_status`: Current marketing status
- `products[].te_code`: Therapeutic equivalence code

## Error Handling

The tool provides comprehensive error handling:

- **Rate Limiting**: Automatic retry with exponential backoff
- **Timeout Handling**: 30-second timeout with graceful failure
- **Invalid Queries**: Clear error messages for malformed searches
- **API Errors**: Detailed error information from FDA API

## Integration with Target Identification Platform

This tool is designed to work with the 5-agent architecture:

1. **Drug Profile Analysis Agent**: Uses `search_drugs_by_name` for comprehensive drug profiling
2. **Patient Risk Assessment Agent**: Uses `search_cardiotoxic_drugs` for safety analysis
3. **Molecular Pathway Mapping Agent**: Uses drug data to understand target interactions
4. **Cardioprotection Target Agent**: Uses cardiotoxicity data to identify protective mechanisms
5. **Drug Design Hypothesis Agent**: Uses regulatory data to inform design decisions

## Integration with Agentcore Gateway

### MCP Protocol

All tool invocations use the Model Context Protocol through the Agentcore Gateway endpoint.

### Authentication

OAuth authentication is configured automatically when creating the gateway:

```bash
python scripts/setup-agentcore-gateway.py --region us-east-1
```

### Rate Limits

- FDA API has rate limits (1000 requests per hour for unauthenticated)
- Tool implements caching and request optimization
- Agentcore Gateway provides built-in rate limiting and retry logic

## Deployment

### Step 1: Deploy the Lambda Function

Deploy the CDK stack to create the FDA Lambda function:

```bash
npm run cdk deploy
```

### Step 2: Setup Agentcore Gateway

#### Option A: Create a New Gateway

Create a new Agentcore Gateway with the FDA tool:

```bash
python scripts/setup-agentcore-gateway.py --region us-east-1 --gateway-name fda-drug-search-gateway
```

#### Option B: Add to Existing Gateway

Add the FDA tool to an existing Agentcore Gateway:

```bash
python scripts/setup-agentcore-gateway.py --region us-east-1 --gateway-id your-existing-gateway-id
```

Both options will:

1. Configure the FDA Lambda function as a target
2. Set up the tool schema for MCP compatibility
3. Provide connection information for agents

### Step 3: Connect Agents

Use the MCP endpoint and OAuth credentials to connect your agents:

```
MCP Endpoint: https://<gateway-id>.gateway.<region>.amazonaws.com/mcp
OAuth Client ID: <client-id>
OAuth Scope: <scope>
```

## Testing

Run the test script to validate functionality:

```bash
cd lib/stacks/backend/rest-api/fda-drug-search
python test_fda_tool.py
```

## Examples for Different Agent Types

### Drug Profile Analysis Agent

```javascript
// Search for comprehensive drug information
const drugProfile = await fdaApi.post("/fda/search", {
    search: 'products.brand_name:"Herceptin"',
    limit: 5,
});

// Extract key information
const drug = drugProfile.data.results[0];
const activeIngredients = drug.processed_info.active_ingredients;
const approvalDates = drug.processed_info.approval_dates;
```

### Patient Risk Assessment Agent

```javascript
// Find drugs with cardiotoxicity concerns
const cardiotoxicDrugs = await fdaApi.post("/fda/search", {
    search: "products.active_ingredients.name:(trastuzumab OR doxorubicin OR anthracycline)",
    limit: 50,
    sort: "submissions.submission_status_date:desc",
});

// Analyze risk patterns
const riskFactors = cardiotoxicDrugs.data.results.map((drug) => ({
    name: drug.processed_info.active_ingredients[0],
    approvalDate: drug.processed_info.approval_dates[0],
    sponsor: drug.sponsor_name,
}));
```

### Molecular Pathway Mapping Agent

```javascript
// Find all monoclonal antibodies for pathway analysis
const monoclonalAntibodies = await fdaApi.post("/fda/search", {
    search: 'products.active_ingredients.name:*mab AND submissions.submission_status:"Approved"',
    limit: 100,
});

// Group by target pathways (would require additional processing)
const targetAnalysis = monoclonalAntibodies.data.results.reduce((acc, drug) => {
    const ingredient = drug.processed_info.active_ingredients[0];
    // Additional pathway mapping logic here
    return acc;
}, {});
```

## Best Practices

1. **Use Specific Searches**: More specific queries return more relevant results
2. **Implement Caching**: Cache frequently accessed drug information
3. **Handle Pagination**: Use skip/limit for large result sets
4. **Process Results**: Use the `processed_info` field for easier data extraction
5. **Error Recovery**: Implement retry logic for transient failures
6. **Rate Limiting**: Respect FDA API rate limits and implement backoff strategies

## Support

For issues or questions about the FDA Drug Search Tool:

1. Check the `/fda/help` endpoint for complete documentation
2. Review the test script for usage examples
3. Consult the FDA API documentation: https://open.fda.gov/apis/drug/drugsfda/
