# Technology Stack & Development Guidelines

## Architecture

Cloud-native, multi-agent AI architecture leveraging AWS services with a focus on scalable AI orchestration, real-time chat interactions, and comprehensive biomedical data integration using Strands SDK for agent development.

## Core AI & Agent Technologies

- **Strands SDK** for all AI agent development and orchestration
- **AWS Bedrock AgentCore** for foundational agent capabilities and model access
- **AWS Bedrock Claude 3** for advanced reasoning and analysis
- **Amazon Titan** for embeddings and text processing
- **AWS Bedrock Knowledge Bases** for biomedical literature and database integration

## Frontend Technologies

- **React 18** with TypeScript for modern, type-safe development
- **AWS Amplify UI** for consistent component library and authentication
- **React Query** for efficient data fetching and caching
- **Recharts & D3.js** for molecular pathway visualization and data charts
- **React Markdown** for rendering AI agent responses with rich formatting
- **WebSocket support** for real-time chat interactions

## Backend Technologies

- **Node.js with Express.js** for API gateway and chat orchestration
- **Python with FastAPI** for agent services and biomedical data processing
- **Strands SDK Agent Runtime** for agent execution and coordination
- **TypeScript** for type safety across the stack

## AWS Services

### AI & Machine Learning

- **Amazon Bedrock** for foundation models and agent capabilities
- **Amazon Bedrock AgentCore** for agent orchestration and tool calling
- **Amazon Bedrock Knowledge Bases** for RAG with biomedical literature
- **Amazon SageMaker** for custom ML models and fine-tuning
- **Amazon Comprehend Medical** for biomedical text analysis
- **Amazon Kendra** for intelligent search across research documents

### Compute & Orchestration

- **Amazon ECS Fargate** for containerized agent services
- **AWS Lambda** for serverless functions and API endpoints
- **AWS Step Functions** for complex agent workflow orchestration
- **Amazon EventBridge** for event-driven agent communication

### Data & Storage

- **Amazon RDS PostgreSQL** for structured research data and user sessions
- **Amazon DynamoDB** for real-time chat history and agent state
- **Amazon ElastiCache Redis** for session management and caching
- **Amazon S3** for biomedical datasets, literature, and file storage
- **Amazon Timestream** for time-series analysis data

### Integration & APIs

- **Amazon API Gateway** for secure API management and rate limiting
- **AWS AppSync** for real-time GraphQL subscriptions
- **Amazon EventBridge** for agent-to-agent communication
- **AWS Systems Manager Parameter Store** for API keys and configuration

### Security & Compliance

- **Amazon Cognito** for user authentication and authorization
- **AWS IAM** for fine-grained access control
- **AWS Secrets Manager** for API credentials and database passwords
- **AWS CloudTrail** for audit logging and compliance
- **AWS WAF** for web application security

### Biomedical Data Integration

- **Amazon API Gateway** for external biomedical API proxying
- **AWS Lambda** for data transformation and normalization
- **Amazon S3** for caching external dataset downloads
- **Amazon ElastiCache** for frequently accessed biomedical data

## Agent Architecture with Strands SDK

### Agent Types

```typescript
// Drug Profile Analysis Agent
class DrugProfileAgent extends StrandsAgent {
    tools: [PubMedAPI, FDADrugDB, ClinicalTrialsAPI, DrugBankAPI, ChEMBLAPI];
    capabilities: [MechanismAnalysis, ToxicityAssessment, PharmacokineticAnalysis];
}

// Patient Risk Assessment Agent
class PatientRiskAgent extends StrandsAgent {
    tools: [OpenFDAAPI, FAERSAPI, ProjectDataSphere, UKBiobank];
    capabilities: [PopulationAnalysis, BiomarkerIdentification, RiskStratification];
}

// Molecular Pathway Mapping Agent
class PathwayMappingAgent extends StrandsAgent {
    tools: [STRINGAPI, ReactomeAPI, KEGGAPI, BioGRIDAPI, WikiPathways];
    capabilities: [ProteinInteractionMapping, PathwayAnalysis, NetworkAnalysis];
}

// Cardioprotection Target Agent
class CardioprotectionAgent extends StrandsAgent {
    tools: [HumanProteinAtlas, GEOAPI, GTExAPI, UniProtAPI, OpenTargets];
    capabilities: [ExpressionAnalysis, TargetIdentification, SafetyAssessment];
}

// Drug Design Hypothesis Agent
class DrugDesignAgent extends StrandsAgent {
    tools: [PDBAPI, SwissDock, ZINCAPI, AlphaFoldAPI, PubChemAPI];
    capabilities: [StructuralAnalysis, MolecularDocking, DesignOptimization];
}
```

### Agent Orchestration

- **Strands Workflow Engine** for multi-agent coordination
- **Amazon Bedrock AgentCore** for tool calling and reasoning
- **Amazon EventBridge** for asynchronous agent communication
- **AWS Step Functions** for complex workflow state management

## Development Tools

- **Infrastructure as Code**: AWS CDK with TypeScript
- **Testing**: Jest, Playwright, React Testing Library, Strands Agent Testing Framework
- **CI/CD**: AWS CodePipeline with automated testing and deployment
- **Monitoring**: Amazon CloudWatch, AWS X-Ray, custom agent performance metrics

## External API Integration

### Biomedical APIs

- **PubMed API**: Literature search and analysis
- **FDA OpenData APIs**: Drug approval and adverse event data
- **ClinicalTrials.gov API**: Clinical trial information
- **UniProt API**: Protein database access
- **STRING API**: Protein interaction networks
- **Reactome API**: Pathway database
- **KEGG API**: Metabolic and signaling pathways
- **Open Targets API**: Target-disease associations

### Data Processing Pipeline

```bash
# API Rate Limiting & Caching
AWS API Gateway → Lambda → ElastiCache → External APIs

# Data Normalization
Raw API Data → Lambda Functions → S3 Storage → Bedrock Knowledge Bases

# Real-time Agent Communication
Agent Request → EventBridge → Target Agent → Response → Chat Interface
```

## Common Commands

### Development Setup

```bash
# Install dependencies
npm install
pip install -r requirements.txt
npm install @strands/sdk

# Start development environment
npm run dev              # Frontend development server
npm run agents:dev       # Strands agent development server
npm run api:dev          # Backend API server

# Agent development
strands agent create DrugProfileAgent
strands agent test DrugProfileAgent
strands workflow deploy target-id-flow
```

### Testing

```bash
npm test                 # Run unit tests
npm run test:agents     # Test individual agents
npm run test:e2e        # End-to-end chat testing
npm run test:workflow   # Test agent orchestration

# USPTO Tool Testing
python comprehensive_lambda_test.py  # Complete USPTO Lambda validation suite
python missing_tests_analysis.py    # Advanced test coverage analysis with real API calls
python test_local_lambda.py         # Local development testing
python quick-check.py               # Quick function validation
python test_local_lambda.py         # Local development testing
python quick-check.py               # Quick function validation
```

### Deployment

```bash
npm run build           # Build production assets
strands deploy agents   # Deploy agent services
cdk deploy             # Deploy AWS infrastructure
npm run deploy:prod    # Deploy complete platform
```

## Code Standards

- Use TypeScript for all new code
- Follow Strands SDK agent development patterns
- Implement comprehensive error handling for external API failures
- Use semantic commit messages
- Maintain agent isolation and clear interfaces
- Follow AWS Well-Architected Framework principles
- Implement proper rate limiting for external biomedical APIs
