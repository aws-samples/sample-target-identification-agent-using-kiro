# Implementation Plan

- [x] 1. Create feature branch and setup
  - Create `feat/optimize-agents` branch from current branch
  - Verify branch is active and ready for work
  - _Requirements: 1.1, 1.2, 1.3_

- [x] 2. Optimize Drug Profile Analysis Agent
- [x] 2.1 Read and analyze current implementation
  - Read `agents/drug-profile-analysis-agent/drug_agent.py`
  - Identify current system prompt in `_get_drug_analysis_prompt()` method
  - Count tokens in current prompt
  - _Requirements: 2.1, 2.2, 4.1_

- [x] 2.2 Optimize system prompt following unified agent pattern
  - Reduce prompt to 150-250 tokens following unified agent pattern
  - Keep domain expertise: drug mechanisms, toxicity profiling, pharmacokinetics
  - Keep response guidelines: "Answer ONLY what is asked - be direct and concise"
  - Keep tool references: FDA, ClinicalTrials, ChEMBL
  - Remove verbose explanations and redundant content
  - _Requirements: 2.2, 4.1, 4.2, 4.3, 4.4_

- [x] 2.3 Validate optimization
  - Run getDiagnostics to check for syntax errors
  - Verify prompt is ≤ 250 tokens
  - Calculate token reduction percentage
  - Verify agent follows unified agent pattern
  - _Requirements: 7.1, 7.2, 7.3_

- [x] 3. Optimize Patient Risk Assessment Agent
- [x] 3.1 Read and analyze current implementation
  - Read `agents/patient-risk-assessment-agent/patient_risk_agent.py`
  - Identify current system prompt in `_get_patient_risk_prompt()` method
  - Count tokens in current prompt
  - _Requirements: 2.1, 2.2, 4.1_

- [x] 3.2 Optimize system prompt following unified agent pattern
  - Reduce prompt to 150-250 tokens following unified agent pattern
  - Keep domain expertise: population stratification, biomarker identification, risk correlation
  - Keep response guidelines: "Answer ONLY what is asked - be direct and concise"
  - Keep tool references: OpenFDA, FAERS
  - Remove verbose explanations and redundant content
  - _Requirements: 2.2, 4.1, 4.2, 4.3, 4.4_

- [x] 3.3 Validate optimization
  - Run getDiagnostics to check for syntax errors
  - Verify prompt is ≤ 250 tokens
  - Calculate token reduction percentage
  - Verify agent follows unified agent pattern
  - _Requirements: 7.1, 7.2, 7.3_

- [x] 4. Optimize Cardioprotection Target Agent ✅ COMPLETED
- [x] 4.1 Read and analyze current implementation
  - Read `agents/cardioprotection-target-agent/cardioprotection_agent.py`
  - Identify current system prompt in `_get_cardioprotection_prompt()` method
  - Count tokens in current prompt (~160 tokens)
  - _Requirements: 2.1, 2.2, 4.1_

- [x] 4.2 Optimize system prompt following unified agent pattern
  - Reduced prompt to ~85 tokens following unified agent pattern (47% reduction)
  - Added domain expertise: tissue expression, protective mechanisms, safety profiles
  - Simplified response guidelines: "Answer ONLY what is asked - be direct and concise"
  - Kept tool references: Human Protein Atlas, GEO, GTEx
  - Removed verbose explanations and redundant content
  - _Requirements: 2.2, 4.1, 4.2, 4.3, 4.4_

- [x] 4.3 Validate optimization
  - Agent follows unified agent pattern ✅
  - Prompt is ~85 tokens (well under 250 token limit) ✅
  - Token reduction: 47% ✅
  - All functionality preserved ✅
  - _Requirements: 7.1, 7.2, 7.3_

- [x] 5. Optimize Drug Design Hypothesis Agent
- [x] 5.1 Read and analyze current implementation
  - Read `agents/drug-design-hypothesis-agent/drug_design_agent.py`
  - Identify current system prompt in `_get_drug_design_prompt()` method
  - Count tokens in current prompt
  - _Requirements: 2.1, 2.2, 4.1_

- [x] 5.2 Optimize system prompt following unified agent pattern
  - Reduce prompt to 150-250 tokens following unified agent pattern
  - Keep domain expertise: structural analysis, molecular docking, design optimization
  - Keep response guidelines: "Answer ONLY what is asked - be direct and concise"
  - Keep tool references: PDB, SwissDock, ZINC
  - Remove verbose explanations and redundant content
  - _Requirements: 2.2, 4.1, 4.2, 4.3, 4.4_

- [x] 5.3 Validate optimization
  - Run getDiagnostics to check for syntax errors
  - Verify prompt is ≤ 250 tokens
  - Calculate token reduction percentage
  - Verify agent follows unified agent pattern
  - _Requirements: 7.1, 7.2, 7.3_

- [x] 6. Verify Pathway Mapping Agent optimization
- [x] 6.1 Read and verify current implementation
  - Read `agents/pathway-mapping-agent/pathway_agent.py`
  - Check if system prompt already follows unified agent pattern
  - Count tokens in current prompt
  - _Requirements: 2.1, 2.2, 4.1_

- [x] 6.2 Apply minimal optimization if needed
  - If prompt is already optimized (≤ 250 tokens), document and skip
  - If prompt needs optimization, apply unified agent pattern
  - Verify domain expertise: protein interactions, signaling pathways, network analysis
  - Verify response guidelines are concise
  - _Requirements: 2.2, 4.1, 4.2_

- [x] 6.3 Validate optimization
  - Run getDiagnostics to check for syntax errors
  - Verify prompt is ≤ 250 tokens
  - Document current state (already optimized or newly optimized)
  - _Requirements: 7.1, 7.2, 7.3_

- [x] 7. Optimize Medical Supervisor Agent
- [x] 7.1 Read and analyze current implementation
  - Read `agents/medical-supervisor-agent/supervisor_agent.py`
  - Identify current system prompt in `_get_supervisor_prompt()` method
  - Count tokens in current prompt
  - Note custom methods: `_create_strands_agent()` and `invoke()`
  - _Requirements: 3.1, 3.2, 3.3, 4.1_

- [x] 7.2 Optimize system prompt while preserving routing logic
  - Reduce prompt to 150-250 tokens following unified agent pattern
  - Keep domain expertise: query routing, response synthesis, quality control
  - Keep response guidelines focused on routing and synthesis
  - Preserve agent tool references (drug_profile_analysis_tool, etc.)
  - Remove verbose explanations while maintaining routing instructions
  - DO NOT modify `_create_strands_agent()` method
  - DO NOT modify custom `invoke()` method
  - _Requirements: 3.1, 3.2, 3.3, 4.1, 4.2, 4.3, 4.4, 5.5_

- [x] 7.3 Validate optimization
  - Run getDiagnostics to check for syntax errors
  - Verify prompt is ≤ 250 tokens
  - Calculate token reduction percentage
  - Verify custom methods are preserved
  - Verify agent-as-tools pattern still works
  - _Requirements: 7.1, 7.2, 7.3_

- [x] 8. Create optimization summary documentation
- [x] 8.1 Document optimization results for each agent
  - Create `OPTIMIZATION_SUMMARY.md` in spec directory
  - For each agent, document:
    - Agent name and file path
    - Original token count
    - Optimized token count
    - Reduction percentage
    - Key changes made
  - _Requirements: 8.1, 8.2_

- [x] 8.2 Document expected performance improvements
  - Add expected performance improvements section
  - Reference unified agent results (33-50% faster)
  - Document expected token savings (80-85% reduction)
  - Add notes on consistent performance across agents
  - _Requirements: 8.3_

- [x] 8.3 Document agent-specific considerations
  - Add special notes for medical supervisor agent
  - Document pathway mapping agent status (already optimized or newly optimized)
  - Add any other agent-specific notes discovered during optimization
  - _Requirements: 8.4_

- [ ] 9. Final validation and commit
- [x] 9.1 Run final validation on all optimized agents
  - Run getDiagnostics on all 6 agent files
  - Verify all agents have no syntax errors
  - Verify all prompts are ≤ 250 tokens
  - Verify all agents follow unified agent pattern
  - _Requirements: 7.1, 7.2, 7.3, 7.4_

- [x] 9.2 Commit all changes to feature branch
  - Stage all modified agent files
  - Stage OPTIMIZATION_SUMMARY.md
  - Create commit with descriptive message
  - Verify commit is on `feat/optimize-agents` branch
  - _Requirements: 1.2, 1.3_
