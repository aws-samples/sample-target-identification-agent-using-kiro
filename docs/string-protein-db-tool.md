# STRING Protein Database Tool

The STRING Protein Database Tool provides access to the STRING database for protein-protein interaction analysis, functional enrichment, and network topology analysis. This tool is essential for molecular pathway mapping and target identification in drug discovery.

## Overview

STRING (Search Tool for the Retrieval of Interacting Genes/Proteins) is a database of known and predicted protein-protein interactions. The tool provides 5 specialized functions for comprehensive protein analysis:

1. **search_protein_interactions** - Find protein interaction partners
2. **get_functional_enrichment** - Perform GO/KEGG pathway enrichment analysis  
3. **get_network_data** - Retrieve network topology and clustering information
4. **get_protein_annotations** - Get comprehensive protein functional annotations
5. **resolve_protein_identifiers** - Map between different protein identifier types

## Architecture

### Components

- **Lambda Function**: `agentcore-string-protein-db-tool`
- **AgentCore Gateway**: `LambdaMcpServer-STRING-Gateway`
- **Gateway Target**: `string-protein-db-target`
- **IAM Role**: `mcp-lambda-example-agentcore-gateways`

### Tool Configuration

The tool schema is defined in `tools-list.json` with comprehensive input validation:

```json
{
  "name": "search_protein_interactions",
  "description": "Search STRING database for protein-protein interactions",
  "inputSchema": {
    "type": "object",
    "properties": {
      "proteins": {
        "type": "array",
        "items": {"type": "string"},
        "description": "List of protein identifiers (gene names, UniProt IDs, Ensembl IDs)"
      },
      "species": {
        "type": "integer", 
        "description": "NCBI taxonomy identifier (default: 9606 for Homo sapiens)"
      },
      "limit": {
        "type": "integer",
        "description": "Maximum interactions to return (1-100, default: 10)"
      }
    },
    "required": ["proteins"]
  }
}
```

## Setup and Deployment

### Prerequisites

- AWS CLI configured with appropriate permissions
- Python 3.12+ with required packages
- CDK deployment completed (creates the Lambda function)

### Gateway Setup

1. **Navigate to gateway setup directory**:
   ```bash
   cd lib/stacks/backend/agentcore-tools/string-protein-db/gateway-setup
   ```

2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Create the gateway**:
   ```bash
   python setup_gateway.py
   ```

4. **Verify deployment**:
   ```bash
   python verify_deployment.py
   ```

### Authentication Setup

The gateway uses Cognito OAuth2 client credentials flow:

1. **Get credentials from setup output** or retrieve from Cognito console
2. **Set environment variables**:
   ```bash
   export COGNITO_CLIENT_ID="your-client-id"
   export COGNITO_CLIENT_SECRET="your-client-secret"  
   export COGNITO_TOKEN_URL="https://agentcore-domain.auth.us-east-1.amazoncognito.com/oauth2/token"
   ```

## Testing

### Comprehensive Testing

Run the complete test suite to validate all tool functions:

```bash
python test-gateway-secure.py
```

### Test Coverage

The test suite validates:

- **Gateway connectivity** and authentication
- **All 5 STRING tools** with real protein data
- **Error handling** for invalid inputs
- **Response parsing** and data validation

### Sample Test Results

```
✅ Found 5 tools: [
  'string-protein-db-target___search_protein_interactions',
  'string-protein-db-target___get_functional_enrichment', 
  'string-protein-db-target___get_network_data',
  'string-protein-db-target___get_protein_annotations',
  'string-protein-db-target___resolve_protein_identifiers'
]

🧪 Testing STRING Protein Database tools...
  ✅ search_protein_interactions: Successfully found TP53-BRCA1 interactions
  ✅ get_functional_enrichment: Successfully analyzed cancer-related proteins
  ✅ get_network_data: Successfully retrieved network topology
  ✅ get_protein_annotations: Successfully got protein annotations
  ✅ resolve_protein_identifiers: Successfully mapped identifiers
```

## Usage Examples

### Search Protein Interactions

```python
# Find interactions between TP53 and BRCA1
result = await client.call_tool(
    name="string-protein-db-target___search_protein_interactions",
    arguments={
        "proteins": ["TP53", "BRCA1"],
        "species": 9606,
        "limit": 10
    }
)
```

### Functional Enrichment Analysis

```python
# Analyze cancer-related protein pathways
result = await client.call_tool(
    name="string-protein-db-target___get_functional_enrichment", 
    arguments={
        "proteins": ["TP53", "BRCA1", "EGFR", "MYC", "RB1"],
        "species": 9606
    }
)
```

### Network Analysis

```python
# Get protein interaction network
result = await client.call_tool(
    name="string-protein-db-target___get_network_data",
    arguments={
        "proteins": ["TP53", "BRCA1"],
        "species": 9606,
        "network_type": "functional"
    }
)
```

## Response Format

All tools return structured JSON responses:

```json
{
  "statusCode": 200,
  "body": {
    "success": true,
    "data": {
      "interactions": [...],
      "metadata": {
        "timestamp": "2025-09-05T13:14:29Z",
        "query_parameters": {...},
        "total_results": 42
      }
    }
  }
}
```

## Error Handling

The tool implements comprehensive error handling:

- **Invalid proteins**: Returns empty results gracefully
- **Empty input**: Returns HTTP 400 with validation error
- **Invalid species**: Returns HTTP 500 with error details
- **Rate limiting**: Implements exponential backoff
- **Network errors**: Includes retry logic with circuit breaker

## Troubleshooting

### Common Issues

1. **Access Denied Error**:
   ```
   Access denied while invoking Lambda function
   ```
   **Solution**: Ensure the gateway IAM role has Lambda invoke permissions

2. **Authentication Failed**:
   ```
   Failed to get access token: 401
   ```
   **Solution**: Verify Cognito client credentials and token URL

3. **Gateway Not Found**:
   ```
   Gateway with ID not found
   ```
   **Solution**: Run `setup_gateway.py` to create the gateway

### Verification Commands

```bash
# Check Lambda function
aws lambda get-function --function-name agentcore-string-protein-db-tool

# Check gateway role
aws iam get-role --role-name mcp-lambda-example-agentcore-gateways

# Check SSM parameter
aws ssm get-parameter --name "LambdaMcpServer-STRING-Gateway"
```

## Integration with Target Identification Platform

The STRING Protein Database Tool integrates with the broader Target Identification Platform:

- **Agent 3: Molecular Pathway Mapping Agent** - Uses STRING tools for pathway analysis
- **Agent 4: Cardioprotection Target Agent** - Leverages protein interaction data
- **Agent 5: Drug Design Hypothesis Agent** - Utilizes network topology for target optimization

### Workflow Integration

```yaml
# Example workflow step
- name: pathway_analysis
  agent: molecular-pathway-mapping-agent
  tools:
    - string-protein-db-target___search_protein_interactions
    - string-protein-db-target___get_network_data
  inputs:
    proteins: ["${drug.targets}", "${safety.proteins}"]
    species: 9606
```

## Performance and Scaling

- **Response Time**: Typically 2-5 seconds per query
- **Rate Limits**: Respects STRING API rate limits
- **Caching**: Implements intelligent caching for repeated queries
- **Concurrent Requests**: Supports multiple simultaneous tool calls
- **Memory Usage**: Optimized for 1024MB Lambda configuration

## Security

- **Authentication**: OAuth2 client credentials flow
- **Authorization**: IAM role-based access control
- **Network**: VPC-enabled Lambda with security groups
- **Data**: No sensitive data stored, queries external STRING API
- **Audit**: CloudWatch logging for all tool invocations

## Monitoring

Key metrics to monitor:

- **Tool Success Rate**: Percentage of successful tool calls
- **Response Time**: Average latency per tool function
- **Error Rate**: Failed requests by error type
- **Usage Patterns**: Most frequently used tools and proteins

CloudWatch dashboards available for operational monitoring.