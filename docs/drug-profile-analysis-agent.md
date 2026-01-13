# Drug Profile Analysis Agent

Production-ready AI agent for pharmaceutical analysis, deployed on AWS Bedrock AgentCore with Claude 3.7 Sonnet. Provides focused, query-specific responses for drug analysis.

## Overview

The agent delivers targeted pharmaceutical insights through integrated biomedical databases, optimized for concise responses that directly address specific queries.

## Available Tools

- **PubMed**: Biomedical literature search
- **ChEMBL**: Chemical compound and bioactivity data
- **FDA Drug Database**: Drug approval and regulatory information  
- **ClinicalTrials**: Clinical trial information

## Deployment

```bash
# Deploy complete backend with agent and biomedical tools
cdk deploy Backend
```

## Testing

### Local Testing

```bash
cd lib/stacks/backend/agents/drug-profile-analysis
python test_local.py
```

**Features:**
- Response time tracking for each test
- Performance metrics and success rates  
- Focused on Herceptin analysis scenarios
- Simple logging with timestamps

**Sample Output:**
```
🧪 Drug Profile Analysis Agent - Simple Test Suite
🔍 Test 1/3: What is Herceptin's compound structure? Use only ChEMBL.
✅ Response received in 12.45 seconds

📊 Test Summary
Total tests: 3
Successful: 2
Average response time: 15.23 seconds
```

## Example Queries

```
"What is Herceptin's compound structure? Use only ChEMBL."
"What is the mechanism of action of Herceptin?"
"Find clinical trials for trastuzumab cardiotoxicity"
```

## Agent Characteristics

- **Query-Specific**: Answers only what was asked
- **Concise**: Avoids unnecessary background information  
- **Tool-Focused**: Uses most relevant tools for each query
- **Direct**: No comprehensive analysis unless explicitly requested


