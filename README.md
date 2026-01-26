# Target Identification Platform

## Target ID Overview

The Target Identification Platform is an AI-powered drug discovery platform for pharmaceutical R&D teams. It leverages gen AI to accelerate target identification, risk assessment, and drug design hypothesis generation through intelligent analysis of biomedical datasets and literature.

The platform addresses complex challenges in drug target identification by providing AI-driven insights across drug mechanisms, patient populations, molecular pathways, and safety profiles. It enables pharmaceutical researchers to identify safer, more effective therapeutic targets while reducing development timelines and costs.

## Architecture

The platform uses a cloud-native, AI architecture built on AWS services:

**Core Components:**
- **Strands SDK** for AI agent development and orchestration
- **AWS Bedrock AgentCore** for agent runtime and model access
- **Claude Haiku 4.5** for advanced reasoning and analysis
- **React 18 + TypeScript** for the frontend UI
- **Python + FastAPI** for agent services
- **AWS CDK** for infrastructure as code

**Agent Architecture:**

The platform offers:

**Unified Research Agent** : Single comprehensive agent handling all pharmaceutical research domains with intelligent tool selection and seamless cross-domain integration.

**AWS Services:**
- Amazon Bedrock for foundation models and agent capabilities
- Amazon ECS Fargate for containerized agent services
- Amazon DynamoDB for chat history and agent state
- Amazon S3 for biomedical datasets and file storage
- Amazon Cognito for authentication
- Amazon API Gateway for secure API management
- AWS Lambda for serverless functions

## Key Features

- **Intelligent Drug Profiling**: AI-powered analysis of drug mechanisms, toxicities, and pharmacological properties
- **Patient Risk Stratification**: Advanced analytics for identifying vulnerable patient populations and biomarkers
- **Molecular Pathway Intelligence**: Comprehensive mapping of protein interactions and signaling pathways
- **Target Safety Assessment**: Predictive analysis of cardioprotective and safety mechanisms
- **Drug Design Optimization**: AI-assisted hypothesis generation for improved therapeutic design
- **React-Based Chat Interface**: Modern, responsive UI for real-time agent interactions
- **Persistent Conversation History**: Resume research sessions seamlessly with AgentCore Memory
- **Comprehensive Biomedical Database Access**: 30+ specialized tools via AgentCore Gateway including:
  - **Literature & Clinical**: PubMed, ClinicalTrials.gov, FDA OpenFDA
  - **Drug Discovery**: ChEMBL, DrugBank, PubChem, ZINC
  - **Protein & Genomics**: UniProt, STRING, Ensembl, GTEx, GEO
  - **Pathways**: Reactome, KEGG, WikiPathways
  - **Structural Biology**: PDB, EMDB, AlphaFold
  - **Patents**: USPTO Patent Search
  - **And many more specialized databases**

## Repo Structure

```
target-identification-platform/
├── agents/                         # Strands SDK Agent implementations
│   ├── unified-research-agent/    # Single comprehensive agent (recommended)
│   ├── medical-supervisor-agent/  # Multi-agent coordinator (not deployed in CDK)
│   ├── drug-profile-analysis-agent/
│   ├── patient-risk-assessment-agent/
│   ├── pathway-mapping-agent/
│   ├── cardioprotection-target-agent/
│   ├── drug-design-hypothesis-agent/
│   └── framework/                 # Shared utilities and types
├── lib/                           # AWS CDK infrastructure
│   ├── stacks/                    # CDK stack definitions
│   │   ├── backend/              # Backend services
│   │   │   ├── agentcore-unified-research-agent/
│   │   │   ├── agentcore-memory/
│   │   │   ├── agentcore-stream/
│   │   │   └── agentcore-database-gateway/
│   │   └── frontend/             # React UI deployment
│   └── constructs/               # Reusable CDK constructs
├── gateways/                      # MCP Gateway implementations
│   └── database/                 # Database Gateway - All biomedical tools
│       ├── function/             # Lambda function implementation
│       │   ├── database.py       # Tool definitions (PubMed, FDA, USPTO, etc.)
│       │   └── lambda_function.py
│       └── tool_description/     # Tool schemas for AgentCore
├── tools/                         # Legacy biomedical API tools (deprecated)
├── docs/                          # Documentation
└── scripts/                       # Deployment and utility scripts
```

**Note:** The Unified Research Agent accesses 30+ biomedical database tools via an AgentCore Gateway, adapted from Stanford's [Biomni project](https://github.com/snap-stanford/Biomni). All tools are defined in `gateways/database/function/database.py`.

## Research Agent with Biomni Tools

The platform uses an **AgentCore Gateway** to expose 30+ specialized biomedical database tools to the Unified Research Agent:

```
Unified Research Agent → AgentCore Gateway → 30+ Database Tools
```

### Available Tool Categories

**Literature & Clinical**: PubMed, ClinicalTrials.gov, OpenFDA  
**Drug Discovery**: ChEMBL, PubChem, ZINC, GToPdb  
**Proteins & Genomics**: UniProt, STRING, Ensembl, InterPro  
**Gene Expression**: GEO, GTEx, gnomAD, ClinVar, dbSNP  
**Pathways**: Reactome, KEGG, WikiPathways  
**Structural Biology**: PDB, EMDB, AlphaFold  
**Disease Data**: Open Targets, Monarch, GWAS Catalog  
**Patents**: USPTO Patent Search  
**Specialized**: cBioPortal, PRIDE, JASPAR, ReMap, UCSC, and more

### Implementation

**Source**: Adapted from [Biomni database tools](https://github.com/snap-stanford/Biomni/blob/main/biomni/tool/database.py) and [schemas](https://github.com/snap-stanford/Biomni/tree/main/biomni/tool/schema_db)

**Location**: 
- Tools: `gateways/database/function/database.py`
- Schemas: `gateways/database/function/schema_db/*.pkl`
- Gateway: `lib/stacks/backend/agentcore-database-gateway/`

**Reference**: Based on [AWS Research Agent sample](https://github.com/aws-samples/amazon-bedrock-agents-healthcare-lifesciences/tree/main/agents_catalog/28-Research-agent-biomni-gateway-tools)

## Prerequisites

- **AWS Account** with Bedrock access enabled
- **AWS CLI** configured with credentials
- **Node.js** 18+ and npm
- **Python** 3.11+
- **Docker** (for agent deployment)
- **USPTO API Key** (for patent search functionality)

## Installation

1. **Clone the repository:**
   ```bash
   git clone <repository-url>
   cd target-identification-platform
   ```

2. **Install dependencies:**
   ```bash
   # Install Node.js dependencies
   npm install

   # Install Python dependencies
   pip install -r requirements.txt
   ```

3. **Bootstrap AWS CDK** (first time only):
   ```bash
   cdk bootstrap
   ```

## Configuration

### USPTO API Key Setup

The platform requires a USPTO API key for patent search functionality:

1. **Create `.env` file** in the project root:
   ```bash
   USPTO_API_KEY=your_uspto_api_key_here
   ```

2. **Obtain USPTO API Key**:
   - Register at [USPTO Developer Portal](https://developer.uspto.gov/)
   - Generate an API key for the Patent Application Search API
   - Add the key to your `.env` file


## Deployment

Use the interactive kit menu for all deployment operations:

```bash
npm run kit
```

The kit provides an interactive menu for:
- Configuring AWS credentials
- Bootstrapping your AWS account
- Deploying CDK stacks
- Managing Cognito users
- Testing the frontend locally

## Example Queries

Once deployed, try these queries with the Unified Research Agent:

- "What is the mechanism of action of Herceptin?"
- "Which patient populations are most vulnerable to Herceptin cardiotoxicity?"
- "What proteins interact with HER2 in cardiac tissue?"
- "Search for patents related to HER2-targeted antibody therapies"
- "How could Herceptin be modified to reduce cardiac binding?"
- "Analyze Herceptin's cardiotoxicity risk and suggest safer targeting strategies"

## Documentation

- **Agent Specifications**: `.kiro/specs/` directory
- **Tool Implementations**: `gateways/database/function/database.py`
- **Biomni Project**: [Stanford SNAP Biomni](https://github.com/snap-stanford/Biomni)
- **AWS Reference**: [Research Agent Sample](https://github.com/aws-samples/amazon-bedrock-agents-healthcare-lifesciences/tree/main/agents_catalog/28-Research-agent-biomni-gateway-tools)

