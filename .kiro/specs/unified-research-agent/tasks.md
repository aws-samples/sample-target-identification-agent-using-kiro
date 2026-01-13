# Implementation Plan

- [x] 1. Create unified research agent directory structure
  - Create `agents/unified-research-agent/` directory
  - Set up standard agent file structure matching other agents
  - _Requirements: 1.1, 1.2, 9.1, 9.2_

- [x] 2. Implement UnifiedResearchAgent class
  - [x] 2.1 Create `unified_research_agent.py` with class inheriting from BaseAgent
    - Import BaseAgent from framework
    - Define UnifiedResearchAgent class structure
    - Implement `__init__` method with agent_name and system_prompt
    - _Requirements: 1.1, 1.2_

  - [x] 2.2 Implement system prompt generation method
    - Create `_get_unified_research_prompt()` method
    - Integrate all five domain capabilities into comprehensive prompt
    - Include agent identity and core capabilities section
    - Include response guidelines section
    - Include domain-specific capabilities for all five domains
    - Include tool selection guidance
    - Include cross-domain integration guidance
    - _Requirements: 4.1, 4.2, 4.3, 4.4, 4.5, 4.6, 4.7, 4.8, 4.9, 4.10, 4.11, 4.12_

  - [x] 2.3 Implement required BaseAgent interface methods
    - Implement `get_system_prompt()` returning the unified prompt
    - Implement `get_agent_name()` returning "unified_research_agent"
    - Implement `get_model_max_tokens()` returning 8192
    - Implement `get_model_temperature()` returning 0.25
    - _Requirements: 1.1, 5.1, 5.2, 5.3_

  - [x] 2.4 Create AgentCore entrypoint
    - Instantiate UnifiedResearchAgent
    - Create app from agent instance
    - Implement `@app.entrypoint` decorated invoke function
    - Add observability decorators (tracer, metrics)
    - Implement async streaming response handling
    - _Requirements: 1.2, 7.1, 7.2, 7.3, 7.4_

- [x] 3. Create deployment configuration files
  - [x] 3.1 Create requirements.txt
    - Add strands-agents dependency
    - Add bedrock-agentcore-runtime dependency
    - Add aws-lambda-powertools dependency
    - Add boto3 dependency
    - _Requirements: 9.2_

  - [x] 3.2 Create .bedrock_agentcore.yaml configuration
    - Set agent name to "unified-research-agent"
    - Set description for multi-domain pharmaceutical research
    - Configure runtime as python3.11
    - Set handler to unified_research_agent.invoke
    - Configure memory to 2048 MB
    - Set timeout to 300 seconds
    - Add environment variables (BEDROCK_MODEL_ID, AWS_REGION, LOG_LEVEL, etc.)
    - _Requirements: 5.1, 5.4, 9.3_

  - [x] 3.3 Create deploy.py deployment script
    - Import deploy_utils from framework
    - Define agent configuration (name, description, handler)
    - Implement main deployment function
    - Add framework file copying logic
    - Add deployment validation
    - _Requirements: 9.1, 9.4, 9.5_

  - [x] 3.4 Create .dockerignore file
    - Add standard Python ignore patterns
    - Add test files and directories
    - Add development files
    - _Requirements: 9.1_

- [x] 4. Integrate with base agent framework
  - [x] 4.1 Verify framework path resolution
    - Ensure framework directory is accessible
    - Test multiple path resolution strategies (deployment vs local dev)
    - Verify BaseAgent import works correctly
    - _Requirements: 1.1, 1.2_

  - [x] 4.2 Verify gateway integration inheritance
    - Confirm agent inherits gateway connection logic from BaseAgent
    - Verify tool discovery works through inherited invoke method
    - Test fallback mode when gateway is unavailable
    - _Requirements: 2.1, 2.2, 2.3, 2.4, 6.1, 6.2, 6.3, 6.4_

  - [x] 4.3 Verify observability integration
    - Confirm logging is configured correctly
    - Verify metrics are being collected
    - Test tracing functionality
    - Ensure request IDs are generated and tracked
    - _Requirements: 7.1, 7.2, 7.3, 7.4, 7.5_

- [x] 5. Create comprehensive system prompt
  - [x] 5.1 Write agent identity section
    - Define agent as unified pharmaceutical research agent
    - List all five domain capabilities clearly
    - Establish multi-domain expertise positioning
    - _Requirements: 4.1_

  - [x] 5.2 Write response guidelines section
    - Emphasize focused, concise responses
    - Instruct to answer only what is asked
    - Guide integration across domains when relevant
    - Maintain consistency with specialized agent response style
    - _Requirements: 4.2, 4.3_

  - [x] 5.3 Write drug profile analysis domain section
    - Include mechanism of action analysis guidance
    - Include toxicity profiling guidance
    - Include pharmacokinetic assessment guidance
    - Reference appropriate tools (FDA, ClinicalTrials, ChEMBL)
    - _Requirements: 4.7_

  - [x] 5.4 Write patient risk assessment domain section
    - Include population stratification guidance
    - Include biomarker identification guidance
    - Include risk correlation analysis guidance
    - Reference appropriate clinical data tools
    - _Requirements: 4.8_

  - [x] 5.5 Write molecular pathway mapping domain section
    - Include protein interaction mapping guidance
    - Include pathway analysis guidance
    - Include network analysis guidance
    - Reference appropriate tools (STRING, Reactome, KEGG)
    - _Requirements: 4.9_

  - [x] 5.6 Write cardioprotection target domain section
    - Include tissue-specific expression analysis guidance
    - Include protective mechanism discovery guidance
    - Include safety profile assessment guidance
    - Reference appropriate tools (Human Protein Atlas, GEO, GTEx, UniProt, Open Targets)
    - _Requirements: 4.10_

  - [x] 5.7 Write drug design hypothesis domain section
    - Include structural analysis guidance
    - Include molecular docking guidance
    - Include design optimization guidance
    - Reference appropriate tools (PDB, SwissDock, ZINC, AlphaFold, PubChem)
    - _Requirements: 4.11_

  - [x] 5.8 Write tool selection guidance section
    - Provide guidance for when to use drug databases
    - Provide guidance for when to use clinical data sources
    - Provide guidance for when to use pathway databases
    - Provide guidance for when to use expression databases
    - Provide guidance for when to use structural databases
    - _Requirements: 3.1, 3.2, 3.3, 3.4, 3.5, 4.5_

  - [x] 5.9 Write cross-domain integration section
    - Provide guidance for synthesizing multi-domain insights
    - Explain when to combine findings from multiple domains
    - Guide how to present integrated recommendations
    - _Requirements: 4.4, 4.12, 8.1, 8.2, 8.3, 8.4, 8.5_

- [x] 6. Create test files
  - [x] 6.1 Create test_agent.py for basic functionality tests
    - Test agent initialization
    - Test system prompt generation
    - Test configuration loading
    - Test model parameter retrieval
    - _Requirements: 1.1, 4.1, 5.1, 5.2, 5.3_

  - [ ]* 6.2 Create test_integration.py for gateway integration tests
    - Test gateway connection
    - Test tool discovery
    - Test tool execution
    - Test fallback mode
    - _Requirements: 2.1, 2.2, 2.3, 2.4, 6.1, 6.2, 6.3, 6.4_

  - [ ]* 6.3 Create test_multi_domain.py for multi-domain query tests
    - Test drug profile queries
    - Test patient risk queries
    - Test pathway mapping queries
    - Test cardioprotection queries
    - Test drug design queries
    - Test cross-domain queries
    - _Requirements: 3.1, 3.2, 3.3, 3.4, 3.5, 3.6, 8.1, 8.2, 8.3, 8.4, 8.5_

- [x] 7. Create documentation
  - [x] 7.1 Create README.md for the agent
    - Document agent purpose and capabilities
    - Provide deployment instructions
    - Include usage examples for each domain
    - Document configuration options
    - _Requirements: 1.1, 4.1, 9.1, 9.4_

  - [x] 7.2 Add agent to main project documentation
    - Update main README.md to include unified research agent
    - Document differences from multi-agent approach
    - Provide comparison and use case guidance
    - _Requirements: 1.1_

- [-] 8. Validate and test deployment
  - [x] 8.1 Test local execution
    - Run agent locally with test queries
    - Verify gateway connection works
    - Test fallback mode
    - Verify observability output
    - _Requirements: 1.2, 2.1, 2.2, 2.3, 6.1, 6.2, 6.3, 7.1, 7.2, 7.3_

  - [ ] 8.2 Deploy to AgentCore
    - Run deploy.py script
    - Verify successful deployment
    - Check agent is accessible via AgentCore
    - _Requirements: 9.1, 9.4, 9.5_

  - [ ] 8.3 Test deployed agent
    - Execute test queries against deployed agent
    - Verify tool access through gateway
    - Test error handling and fallback
    - Verify observability data is collected
    - _Requirements: 1.2, 2.1, 2.2, 2.3, 6.1, 6.2, 6.3, 6.4, 7.1, 7.2, 7.3, 7.4_

  - [ ] 8.4 Performance validation
    - Test response times for simple queries
    - Test response times for complex multi-domain queries
    - Verify streaming responses work correctly
    - Monitor resource usage
    - _Requirements: 10.1, 10.2, 10.3, 10.4, 10.5_
