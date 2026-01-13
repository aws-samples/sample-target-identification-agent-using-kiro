# Project Structure & Organization

## Repository Structure

```
target-identification-platform/
├── .kiro/                          # Kiro configuration and specs
│   ├── specs/                      # Agent specifications
│   │   ├── drug-profile-analysis-agent/
│   │   ├── patient-risk-assessment-agent/
│   │   ├── molecular-pathway-mapping-agent/
│   │   ├── cardioprotection-target-agent/
│   │   └── drug-design-hypothesis-agent/
│   └── steering/                   # Project steering rules
├── agents/                         # Strands SDK Agent implementations
│   ├── drug-profile/              # Drug Profile Analysis Agent
│   │   ├── src/
│   │   │   ├── agent.ts           # Main agent implementation
│   │   │   ├── tools/             # PubMed, FDA, ClinicalTrials APIs
│   │   │   ├── prompts/           # Agent-specific prompts
│   │   │   └── types.ts           # TypeScript interfaces
│   │   ├── tests/
│   │   └── strands.config.ts      # Agent configuration
│   ├── patient-risk/              # Patient Risk Assessment Agent
│   │   ├── src/
│   │   │   ├── agent.ts
│   │   │   ├── tools/             # OpenFDA, FAERS APIs
│   │   │   ├── prompts/
│   │   │   └── types.ts
│   │   ├── tests/
│   │   └── strands.config.ts
│   ├── pathway-mapping/           # Molecular Pathway Mapping Agent
│   │   ├── src/
│   │   │   ├── agent.ts
│   │   │   ├── tools/             # STRING, Reactome, KEGG APIs
│   │   │   ├── prompts/
│   │   │   └── types.ts
│   │   ├── tests/
│   │   └── strands.config.ts
│   ├── cardioprotection/          # Cardioprotection Target Agent
│   │   ├── src/
│   │   │   ├── agent.ts
│   │   │   ├── tools/             # Human Protein Atlas, GEO APIs
│   │   │   ├── prompts/
│   │   │   └── types.ts
│   │   ├── tests/
│   │   └── strands.config.ts
│   ├── drug-design/               # Drug Design Hypothesis Agent
│   │   ├── src/
│   │   │   ├── agent.ts
│   │   │   ├── tools/             # PDB, SwissDock, ZINC APIs
│   │   │   ├── prompts/
│   │   │   └── types.ts
│   │   ├── tests/
│   │   └── strands.config.ts
│   └── shared/                    # Shared utilities and types
│       ├── tools/                 # Common API integrations
│       ├── types/                 # Shared TypeScript interfaces
│       └── utils/                 # Utility functions
├── src/                           # Frontend application
│   ├── components/                # React components
│   │   ├── chat/                  # Chat interface components
│   │   ├── visualization/         # Data visualization components
│   │   ├── agents/               # Agent-specific UI components
│   │   └── common/               # Shared UI components
│   ├── hooks/                     # React hooks for agent interactions
│   ├── services/                  # API services and WebSocket connections
│   ├── types/                     # Frontend TypeScript types
│   ├── utils/                     # Utility functions
│   └── assets/                    # Static assets (images, logos)
├── api/                           # Backend API services
│   ├── gateway/                   # API Gateway and routing
│   ├── chat/                      # Chat orchestration service
│   ├── agents/                    # Agent coordination service
│   ├── biomedical/               # Biomedical API integration
│   └── auth/                     # Authentication service
├── infrastructure/                # AWS CDK infrastructure
│   ├── stacks/                   # CDK stack definitions
│   ├── constructs/               # Reusable CDK constructs
│   └── scripts/                  # Deployment scripts
├── workflows/                     # Strands workflows
│   ├── target-identification.yml  # Main workflow definition
│   ├── herceptin-demo.yml        # Demo workflow
│   └── templates/                # Workflow templates
├── data-models.ts                # TypeScript data model definitions
├── Target-ID-Flow-Specification.md  # Detailed agent specifications
└── README.md                     # Project documentation
```

## Agent Organization

The platform is structured around 5 specialized AI agents working collaboratively:

### Agent 1: Drug Profile Analysis Agent

- **Purpose**: Comprehensive drug mechanism and toxicity analysis
- **Tools**: PubMed API, FDA Drug Database, ClinicalTrials.gov API, DrugBank, ChEMBL
- **Capabilities**: Mechanism of action analysis, toxicity profiling, pharmacokinetic assessment
- **Output**: Complete drug profile with safety and efficacy data

### Agent 2: Patient Risk Assessment Agent

- **Purpose**: Identify vulnerable patient populations and risk factors
- **Tools**: OpenFDA Adverse Events API, FAERS, Project Data Sphere, UK Biobank, Medicare Claims
- **Capabilities**: Population stratification, biomarker identification, risk correlation analysis
- **Output**: Patient risk profiles and predictive factors

### Agent 3: Molecular Pathway Mapping Agent

- **Purpose**: Map protein interactions and signaling pathways
- **Tools**: STRING Protein Database, Reactome, KEGG, BioGRID, WikiPathways
- **Capabilities**: Pathway analysis, protein interaction mapping, network analysis
- **Output**: Comprehensive pathway maps and interaction networks

### Agent 4: Cardioprotection Target Agent

- **Purpose**: Identify protective mechanisms and safer targeting strategies
- **Tools**: Human Protein Atlas, GEO, GTEx Portal, UniProt, Open Targets Platform
- **Capabilities**: Expression analysis, target identification, safety mechanism discovery
- **Output**: Cardioprotective target recommendations and mechanisms

### Agent 5: Drug Design Hypothesis Agent

- **Purpose**: Generate optimized drug design hypotheses
- **Tools**: PDB, SwissDock, ZINC Database, AlphaFold DB, PubChem
- **Capabilities**: Structural analysis, molecular docking, design optimization
- **Output**: Modified drug designs with improved safety profiles

## Workflow Architecture

### Multi-Agent Coordination

```yaml
# target-identification.yml
name: Target Identification Workflow
agents:
  - drug-profile-agent
  - patient-risk-agent
  - pathway-mapping-agent
  - cardioprotection-agent
  - drug-design-agent

flow:
  1. initialize_research_context
  2. parallel_analysis:
     - drug_profile_analysis
     - patient_risk_assessment
     - pathway_mapping
  3. integrate_findings
  4. cardioprotection_analysis
  5. design_hypothesis_generation
  6. synthesize_recommendations
```

### Chat Interface Architecture

```typescript
// Chat flow coordination
interface ChatSession {
    sessionId: string;
    currentWorkflow: WorkflowState;
    activeAgents: Agent[];
    messageHistory: Message[];
    researchContext: ResearchContext;
}

// Agent response aggregation
interface AgentResponse {
    agentId: string;
    findings: Finding[];
    recommendations: Recommendation[];
    visualizations: Visualization[];
    nextSteps: NextStep[];
}
```

## Data Models

### Core Research Entities

```typescript
interface Drug {
    id: string;
    name: string;
    mechanism: MechanismOfAction;
    toxicityProfile: ToxicityData;
    pharmacokinetics: PharmacokineticData;
    clinicalData: ClinicalTrialData[];
}

interface Target {
    id: string;
    name: string;
    pathways: Pathway[];
    expression: ExpressionData;
    interactions: ProteinInteraction[];
    safetyProfile: SafetyAssessment;
}

interface Patient {
    demographics: Demographics;
    biomarkers: Biomarker[];
    riskFactors: RiskFactor[];
    outcomes: ClinicalOutcome[];
}

interface ResearchContext {
    primaryDrug: Drug;
    targetIndication: string;
    safetyObjectives: SafetyObjective[];
    researchQuestions: ResearchQuestion[];
}
```

### Agent Communication

```typescript
interface AgentMessage {
    fromAgent: string;
    toAgent?: string;
    type: "REQUEST" | "RESPONSE" | "NOTIFICATION";
    payload: any;
    timestamp: Date;
    correlationId: string;
}

interface WorkflowState {
    currentStep: string;
    completedSteps: string[];
    agentStates: Map<string, AgentState>;
    sharedContext: SharedContext;
}
```

## Development Workflow

### Agent Development Process

1. **Specification**: Define agent capabilities and tools in `.kiro/specs/`
2. **Implementation**: Develop agent using Strands SDK patterns
3. **Tool Integration**: Connect to biomedical APIs with proper error handling
4. **Testing**: Comprehensive unit and integration testing
5. **Workflow Integration**: Connect agent to multi-agent workflows

### Chat Interface Development

1. **Component Development**: Build React components for chat interactions
2. **Agent Integration**: Connect UI to agent responses via WebSocket
3. **Visualization**: Implement data visualization for agent findings
4. **State Management**: Manage chat sessions and agent coordination

### API Integration Guidelines

```typescript
// Biomedical API wrapper pattern
class BiomedicalAPIWrapper {
    async query(params: APIParams): Promise<APIResponse> {
        // Rate limiting
        await this.rateLimiter.wait();

        // Caching layer
        const cached = await this.cache.get(params);
        if (cached) return cached;

        // API call with retry logic
        const response = await this.apiCall(params);

        // Cache response
        await this.cache.set(params, response);

        return response;
    }
}
```

## Deployment Architecture

### Environment Structure

- **Development**: Local development with mock APIs
- **Staging**: Full AWS environment with rate-limited external APIs
- **Production**: Scaled environment with comprehensive monitoring

### Infrastructure Components

```bash
# Core services
├── ECS Fargate clusters for agent services
├── API Gateway for external API management
├── Bedrock AgentCore for agent orchestration
├── DynamoDB for chat session management
├── S3 for biomedical data caching
└── CloudWatch for comprehensive monitoring
```

## Code Organization Principles

- **Agent Isolation**: Each agent operates independently with clear interfaces
- **Tool Abstraction**: Common API patterns for biomedical data access
- **Type Safety**: Comprehensive TypeScript usage across all components
- **Error Handling**: Robust error handling for external API dependencies
- **Monitoring**: Comprehensive logging and metrics for agent performance
- **Security**: Secure credential management for all external APIs
