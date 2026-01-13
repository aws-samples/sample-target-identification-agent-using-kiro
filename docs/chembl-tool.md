# ChEMBL Chemical Database Tool

## Overview

The ChEMBL AgentCore Tool provides comprehensive access to the ChEMBL chemical database through Amazon Bedrock AgentCore Gateway. This tool enables AI systems to perform drug discovery and chemical analysis by accessing ChEMBL's extensive collection of bioactive compounds, targets, and bioactivity data.

## Current Capabilities

The ChEMBL tool is currently deployed with core functionality for chemical compound analysis and drug discovery workflows:

### ✅ Implemented Features

#### Core Chemical Search & Retrieval
- **`search_compounds`**: Search for chemical compounds by name, structure, or identifier
- **`get_compound_info`**: Retrieve detailed information about specific compounds using ChEMBL IDs
- **`get_compound_structure`**: Get structural data and molecular properties for compounds

#### Target Analysis & Drug Discovery
- **`search_targets`**: Search for biological targets (proteins, enzymes, receptors)
- **`get_target_info`**: Retrieve detailed target information including sequences and classifications

#### Bioactivity & Assay Data
- **`search_activities`**: Search bioactivity data by target, compound, or activity type
- **`get_assay_info`**: Retrieve assay protocols and experimental details

#### Batch Processing
- **`batch_compound_lookup`**: Efficiently retrieve information for multiple compounds simultaneously

### Enhanced Event Processing

The ChEMBL tool implements sophisticated event processing with intelligent parameter inference:

#### Multi-Format Support
- **MCP Protocol**: Supports standard `tools/call` format with structured parameters
- **Custom AgentCore**: Handles various custom event formats with flexible parameter extraction
- **Parameter-Only**: Intelligently infers tool operations from parameter patterns alone

#### Intelligent Parameter Inference
The tool automatically maps parameter patterns to specific operations:

```typescript
// Parameter Pattern → Tool Operation Mapping
query → search_compounds                    // General compound search
chembl_id → get_compound_info              // Specific compound lookup
query + target_type → search_targets       // Target-specific search
target_chembl_id → search_activities       // Target-based activity search
molecule_chembl_id → search_activities     // Compound-based activity search
chembl_ids[] → batch_compound_lookup       // Batch operations
```

#### Smart Context Detection
- **Complex Parameter Combinations**: Handles multi-parameter scenarios like activity searches
- **Fallback Logic**: Graceful defaults when parameter inference is unclear
- **Tool Name Normalization**: Automatic removal of `CHEMBL___` prefixes for consistent routing

## API Integration

### ChEMBL Web Services
- **Base URL**: `https://www.ebi.ac.uk/chembl/api/data`
- **Format**: JSON responses with comprehensive metadata
- **Rate Limiting**: Built-in request throttling and caching
- **Error Handling**: Robust error handling with detailed error messages

### Response Format
All ChEMBL tool responses follow a consistent structure:

```json
{
  "request_id": "unique-request-identifier",
  "tool_name": "search_compounds",
  "result": {
    "query": "aspirin",
    "totalResults": 150,
    "returnedResults": 25,
    "results": [...]
  },
  "execution_time_ms": 1250
}
```

## Usage Examples

### Compound Structure Analysis
```python
# Search for Herceptin/trastuzumab compound structure
payload = {
    "query": "trastuzumab"
}
# Tool automatically infers: search_compounds
```

### Target Analysis
```python
# Get information about HER2 receptor
payload = {
    "chembl_id": "CHEMBL1824"
}
# Tool automatically infers: get_target_info
```

### Bioactivity Search
```python
# Find activities for a specific target
payload = {
    "target_chembl_id": "CHEMBL1824",
    "activity_type": "IC50",
    "limit": 50
}
# Tool automatically infers: search_activities
```

### Batch Operations
```python
# Lookup multiple compounds efficiently
payload = {
    "chembl_ids": ["CHEMBL25", "CHEMBL1824", "CHEMBL267"]
}
# Tool automatically infers: batch_compound_lookup
```

## Integration with Drug Profile Analysis Agent

The ChEMBL tool is actively integrated into the Drug Profile Analysis Agent for comprehensive chemical analysis:

### Core Use Cases
- **Compound Structure Analysis**: Retrieve molecular structures and properties for drug compounds
- **Target Identification**: Analyze biological targets and their associated compounds
- **Bioactivity Profiling**: Access experimental bioactivity data for safety and efficacy assessment
- **Chemical Space Exploration**: Batch analysis of related compounds and chemical series

### Agent Integration
```python
# Agent automatically discovers and uses ChEMBL tools via gateway
gateway_tools = streamable_http_mcp_client.list_tools_sync()
agent = Agent(
    tools=gateway_tools,  # Includes ChEMBL tools
    system_prompt=SYSTEM_PROMPT,
    model=model
)

# Example query that triggers ChEMBL usage
response = agent("What is Herceptin's compound structure? Use only ChEMBL.")
```

## Configuration

### Environment Variables
```bash
# ChEMBL API Configuration
CHEMBL_API_BASE_URL=https://www.ebi.ac.uk/chembl/api/data
CHEMBL_API_TIMEOUT=30000
CHEMBL_USER_AGENT=ChEMBL-AgentCore-Tool/1.0.0

# Gateway Integration
AGENTCORE_CHEMBL_LAMBDA_ARN=arn:aws:lambda:region:account:function:name
```

### Lambda Function Configuration
- **Runtime**: Node.js 18.x
- **Memory**: 512 MB
- **Timeout**: 30 seconds
- **VPC**: Configured for secure network access
- **IAM**: Minimal permissions for ChEMBL API access

## Performance & Reliability

### Optimization Features
- **Request Caching**: Intelligent caching of ChEMBL API responses
- **Rate Limiting**: Built-in throttling to respect API limits
- **Retry Logic**: Automatic retry with exponential backoff
- **Timeout Handling**: Configurable timeouts for reliable operation

### Monitoring
- **Execution Metrics**: Response time tracking and performance monitoring
- **Error Logging**: Comprehensive error logging with request correlation
- **Usage Analytics**: Tool usage patterns and performance insights

## Current Implementation Status

### Production-Ready Tools (8 tools)
The ChEMBL tool currently provides **8 fully implemented and tested tools** for immediate use:

1. **search_compounds** - Compound search and discovery
2. **get_compound_info** - Detailed compound information retrieval
3. **get_compound_structure** - Molecular structure and properties
4. **search_targets** - Biological target search
5. **get_target_info** - Target information and classification
6. **search_activities** - Bioactivity data search
7. **get_assay_info** - Assay protocol and experimental details
8. **batch_compound_lookup** - Efficient batch processing

### Removed Placeholder Tools
The following tools have been **removed** from the current implementation to maintain production quality:
- Similarity search and substructure searching
- ADMET property analysis
- Drug mechanism analysis
- Cross-reference integration
- Advanced computational chemistry features

### Future Expansion
The ChEMBL tool architecture supports adding new capabilities as needed:
- Tools can be re-implemented based on specific use case requirements
- Integration with additional ChEMBL API endpoints
- Enhanced analytical capabilities for specialized workflows

### Integration Opportunities
- **Reactome Integration**: Pathway analysis combining ChEMBL targets with Reactome pathways
- **AlphaFold Integration**: Structure-activity relationships using protein structures
- **Clinical Data**: Integration with ClinicalTrials and FDA data for comprehensive drug profiles

## Troubleshooting

### Common Issues
1. **Parameter Inference Failures**: Check parameter naming and structure
2. **ChEMBL API Timeouts**: Verify network connectivity and API status
3. **Invalid ChEMBL IDs**: Ensure proper ChEMBL identifier format (e.g., CHEMBL25)
4. **Rate Limiting**: Monitor request frequency and implement appropriate delays

### Debug Information
Enable detailed logging to troubleshoot issues:
```bash
# Check CloudWatch logs for detailed execution information
aws logs tail /aws/lambda/chembl-tool-function --follow

# Verify gateway connectivity
python lib/stacks/backend/agentcore-tools/chembl/test_agentcore_tool.py
```

## Related Documentation
- [Gateway Tool Integration](./gateway-tool-integration.md)
- [Drug Profile Analysis Agent](./drug-profile-analysis-agent.md)
- [Backend Integration Summary](./backend-integration-summary.md)
- [ChEMBL Web Services Documentation](https://chembl.gitbook.io/chembl-interface-documentation/web-services)