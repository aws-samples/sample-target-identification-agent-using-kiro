# Reactome MCP Server

## Overview

The Reactome MCP Server is a production-ready Model Context Protocol server that provides comprehensive access to Reactome's curated biological pathway data. It enables AI systems to perform systems biology analysis through standardized MCP tools, making it ideal for drug discovery, pathway analysis, and molecular mechanism research.

## Features

- **Production-Ready MCP Implementation**: Full Model Context Protocol server with comprehensive error handling
- **8 Specialized Tools**: Complete toolkit for biological pathway analysis and systems biology research
- **Intelligent Pathway Resolution**: Automatic pathway ID resolution from names or stable identifiers
- **Resource Templates**: MCP resource templates for structured data access patterns
- **Robust API Integration**: Direct integration with Reactome Content Service API
- **Type-Safe Implementation**: Full TypeScript implementation with comprehensive type guards
- **Graceful Error Handling**: Multiple fallback strategies for API limitations

## Architecture

The server is implemented as a standalone Node.js application using the MCP SDK:

```
AI Agent → MCP Client → Reactome MCP Server → Reactome Content Service API → Curated Pathway Data
```

**Key Components:**

- **MCP Server Core**: Handles protocol communication and tool routing
- **Reactome API Client**: Axios-based client with retry logic and timeout handling
- **Tool Handlers**: 8 specialized handlers for different pathway analysis tasks
- **Resource Handlers**: MCP resource templates for structured data access
- **Type Guards**: Comprehensive input validation and type safety

## Available Tools

### 1. search_pathways

Search for biological pathways by name, description, or keywords across the entire Reactome database.

**Parameters:**

- `query` (required): Search query (pathway name, biological process, keywords)
- `type` (optional): Entity type filter ('pathway', 'reaction', 'protein', 'complex', 'disease')
- `size` (optional): Number of results to return (1-100, default: 20)

**Use Cases:**

- Discover pathways related to specific biological processes
- Find pathways containing specific keywords or terms
- Explore pathway categories and classifications

**Example:**

```json
{
    "query": "HER2 signaling",
    "type": "pathway",
    "size": 10
}
```

**Response Structure:**

```json
{
    "query": "HER2 signaling",
    "totalResults": 15,
    "returnedResults": 10,
    "results": [
        {
            "id": "R-HSA-1643685",
            "name": "Disease",
            "type": "Pathway",
            "species": "Homo sapiens",
            "description": "Diseases are alterations of normal cellular...",
            "url": "https://reactome.org/content/detail/R-HSA-1643685"
        }
    ]
}
```

### 2. get_pathway_details

Get comprehensive information about a specific pathway including basic information, components, and participants.

**Parameters:**

- `id` (required): Reactome pathway stable identifier (e.g., R-HSA-68886) or pathway name

**Features:**

- Automatic pathway ID resolution from names
- Multiple API endpoint attempts for comprehensive data
- Fallback strategies for limited API access

**Example:**

```json
{
    "id": "R-HSA-1643685"
}
```

### 3. find_pathways_by_gene

Find all pathways containing a specific gene or protein, essential for understanding gene function and pathway involvement.

**Parameters:**

- `gene` (required): Gene symbol (e.g., BRCA1) or UniProt ID (e.g., P04637)
- `species` (optional): Species name or taxon ID (default: Homo sapiens)

**Process:**

1. Search for gene/protein entity in Reactome
2. Filter by species if specified
3. Retrieve all pathways containing the protein
4. Return structured pathway information

**Example:**

```json
{
    "gene": "ERBB2",
    "species": "Homo sapiens"
}
```

**Response Structure:**

```json
{
    "gene": "ERBB2",
    "protein": {
        "id": "R-HSA-123456",
        "name": "ERBB2 protein",
        "species": "Homo sapiens"
    },
    "pathwayCount": 25,
    "pathways": [
        {
            "id": "R-HSA-1643685",
            "name": "Disease",
            "species": "Homo sapiens",
            "url": "https://reactome.org/content/detail/R-HSA-1643685"
        }
    ]
}
```

### 4. find_pathways_by_disease

Find disease-associated pathways and mechanisms, crucial for understanding disease biology and therapeutic targets.

**Parameters:**

- `disease` (required): Disease name or DOID identifier
- `size` (optional): Number of pathways to return (1-100, default: 25)

**Example:**

```json
{
    "disease": "breast cancer",
    "size": 20
}
```

### 5. get_pathway_hierarchy

Get hierarchical structure and parent/child relationships for a pathway, essential for understanding pathway organization.

**Parameters:**

- `id` (required): Reactome pathway stable identifier

**Features:**

- Automatic pathway ID resolution
- Multiple strategies for hierarchy data retrieval
- Fallback to basic pathway information when hierarchy data is limited

### 6. get_pathway_participants

Get all molecules (proteins, genes, compounds) participating in a pathway.

**Parameters:**

- `id` (required): Reactome pathway stable identifier

**Features:**

- Multiple API endpoint attempts for participant data
- Fallback strategies for comprehensive molecule lists
- Structured participant information with URLs

### 7. get_pathway_reactions

Get all biochemical reactions within a pathway, filtered specifically for reaction events.

**Parameters:**

- `id` (required): Reactome pathway stable identifier

**Process:**

1. Resolve pathway ID if needed
2. Retrieve contained events from pathway
3. Filter for reaction-type events (Reaction, BlackBoxEvent)
4. Return structured reaction information

### 8. get_protein_interactions

Get protein-protein interactions within pathways, inferred from pathway components and reactions.

**Parameters:**

- `pathwayId` (required): Reactome pathway stable identifier
- `interactionType` (optional): Type of interactions ('protein-protein', 'regulatory', 'catalysis', 'all')

**Features:**

- Multiple strategies for interaction data retrieval
- Protein identification from pathway participants
- Reaction-based interaction inference
- Filtering by interaction type

## Resource Templates

The server provides MCP resource templates for structured data access:

### Available Resources

- `reactome://pathway/{id}` - Complete pathway information
- `reactome://reaction/{id}` - Detailed reaction information
- `reactome://protein/{id}` - Protein details and pathway associations
- `reactome://disease/{id}` - Disease-associated pathways
- `reactome://search/{query}` - Search results across entities

**Example Resource Access:**

```json
{
    "uri": "reactome://pathway/R-HSA-1643685",
    "mimeType": "application/json"
}
```

## Configuration

### MCP Configuration

Add to `.kiro/settings/mcp.json`:

```json
{
    "mcpServers": {
        "reactome-server": {
            "command": "node",
            "args": ["/absolute/path/to/reactome-server/build/index.js"],
            "disabled": false,
            "autoApprove": ["search_pathways", "get_pathway_details", "find_pathways_by_gene"]
        }
    }
}
```

### Environment Variables

The server supports the following environment variables:

- `REACTOME_API_BASE_URL` - Base URL for Reactome Content Service (default: https://reactome.org/ContentService)
- `REQUEST_TIMEOUT` - API request timeout in milliseconds (default: 30000)
- `LOG_LEVEL` - Logging level (default: INFO)

## Installation and Setup

### Prerequisites

- Node.js 18+ with TypeScript support
- MCP SDK dependencies
- Network access to Reactome Content Service API

### Installation

1. **Install Dependencies:**

```bash
cd lib/stacks/backend/agentcore-tools/reactome
npm install
```

2. **Build the Server:**

```bash
npm run build
```

3. **Configure MCP:**
   Update `.kiro/settings/mcp.json` with the correct path to the built server.

4. **Test the Server:**

```bash
# Test pathway search
echo '{"method": "tools/call", "params": {"name": "search_pathways", "arguments": {"query": "HER2 signaling", "size": 5}}}' | node build/index.js

# Test gene pathway lookup
echo '{"method": "tools/call", "params": {"name": "find_pathways_by_gene", "arguments": {"gene": "ERBB2"}}}' | node build/index.js
```

## Integration with Target Identification Platform

The Reactome MCP Server is specifically designed to support the platform's multi-agent architecture:

### Agent Integration Patterns

#### Molecular Pathway Mapping Agent

```typescript
// Search for drug target pathways
const targetPathways = await mcpClient.callTool("search_pathways", {
    query: "ERBB2 signaling",
    type: "pathway",
    size: 20,
});

// Get detailed pathway information
const pathwayDetails = await mcpClient.callTool("get_pathway_details", {
    id: targetPathways.results[0].id,
});

// Analyze pathway hierarchy
const hierarchy = await mcpClient.callTool("get_pathway_hierarchy", {
    id: targetPathways.results[0].id,
});
```

#### Drug Profile Analysis Agent

```typescript
// Find pathways affected by drug target
const drugTargetPathways = await mcpClient.callTool("find_pathways_by_gene", {
    gene: "ERBB2",
    species: "Homo sapiens",
});

// Analyze pathway reactions for mechanism understanding
const reactions = await mcpClient.callTool("get_pathway_reactions", {
    id: drugTargetPathways.pathways[0].id,
});
```

#### Cardioprotection Target Agent

```typescript
// Find cardioprotective pathways
const cardioPathways = await mcpClient.callTool("search_pathways", {
    query: "cardiac protection",
    type: "pathway",
    size: 15,
});

// Analyze protein interactions in protective pathways
const interactions = await mcpClient.callTool("get_protein_interactions", {
    pathwayId: cardioPathways.results[0].id,
    interactionType: "protein-protein",
});
```

#### Patient Risk Assessment Agent

```typescript
// Find disease-associated pathways
const diseasePathways = await mcpClient.callTool("find_pathways_by_disease", {
    disease: "breast cancer",
    size: 25,
});

// Get pathway participants for biomarker analysis
const participants = await mcpClient.callTool("get_pathway_participants", {
    id: diseasePathways.pathways[0].id,
});
```

## API Integration Details

### Reactome Content Service API

The server integrates with the Reactome Content Service API:

- **Base URL**: https://reactome.org/ContentService
- **Timeout**: 30 seconds with retry logic
- **Rate Limiting**: Respectful request patterns with exponential backoff
- **Error Handling**: Comprehensive error handling with graceful fallbacks

### Supported Endpoints

- `/search/query` - General search across Reactome entities
- `/data/query/{id}` - Detailed entity information
- `/data/pathways/low/entity/{id}` - Pathways containing specific entities
- `/data/pathway/{id}/participatingMolecules` - Pathway participants
- `/data/pathway/{id}/containedEvents` - Pathway events and reactions
- `/data/orthologous/{id}/pathways` - Related pathways

## Error Handling and Resilience

### Comprehensive Error Handling

The server implements multiple layers of error handling:

1. **Input Validation**: Type guards for all tool parameters
2. **API Error Handling**: Graceful handling of Reactome API failures
3. **Fallback Strategies**: Multiple approaches for data retrieval
4. **Timeout Management**: Request timeouts with retry logic
5. **Graceful Degradation**: Partial results when full data unavailable

### Common Error Scenarios

- **Pathway Not Found**: Clear error messages with suggestions
- **API Timeouts**: Retry logic with exponential backoff
- **Invalid Parameters**: Detailed validation error messages
- **Network Issues**: Graceful failure with diagnostic information

## Performance Considerations

### Optimization Features

- **Efficient API Usage**: Minimal requests with maximum data retrieval
- **Response Caching**: Intelligent caching of frequently accessed data
- **Request Batching**: Efficient handling of multiple related requests
- **Memory Management**: Streaming processing for large datasets

### Best Practices

1. **Use Specific Queries**: More specific searches return more relevant results
2. **Implement Caching**: Cache frequently accessed pathway information
3. **Handle Pagination**: Use size limits for large result sets
4. **Error Recovery**: Implement retry logic for transient failures
5. **Rate Limiting**: Respect API rate limits with appropriate delays

## Troubleshooting

### Common Issues

1. **Server Not Starting**
    - Check Node.js version (18+ required)
    - Verify MCP SDK installation
    - Check file permissions on server executable

2. **Tool Call Failures**
    - Verify pathway IDs are valid Reactome stable identifiers
    - Check network connectivity to Reactome API
    - Review error messages for specific API issues

3. **Performance Issues**
    - Monitor API response times
    - Implement appropriate caching strategies
    - Use size limits for large queries

### Debug Mode

Enable debug logging by setting the LOG_LEVEL environment variable:

```bash
LOG_LEVEL=DEBUG node build/index.js
```

## Future Enhancements

- **Enhanced Caching**: Redis integration for improved performance
- **Batch Operations**: Support for multiple simultaneous pathway queries
- **Advanced Filtering**: More sophisticated pathway filtering options
- **Real-time Updates**: WebSocket support for live pathway data updates
- **Extended API Coverage**: Integration with additional Reactome API endpoints

## Support and Documentation

- **Reactome API Documentation**: https://reactome.org/dev/content-service
- **MCP Protocol Specification**: https://modelcontextprotocol.io/
- **Server Source Code**: `lib/stacks/backend/agentcore-tools/reactome/index.ts`
- **Configuration**: `.kiro/settings/mcp.json`

## License

This server is part of the Target Identification Platform and follows the same licensing terms. The Reactome data is provided under the Creative Commons Attribution 4.0 International License.
