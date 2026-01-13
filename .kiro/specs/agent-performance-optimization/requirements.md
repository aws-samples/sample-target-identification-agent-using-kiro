# Requirements Document

## Introduction

This feature aims to apply the proven performance optimizations from the unified research agent to all other agents in the platform, including specialized research agents and the medical supervisor agent. The unified research agent achieved 33-50% performance improvements through system prompt optimization (85% token reduction). The same optimization approach should be systematically applied to ensure consistent, fast performance across all agents in the platform.

The optimization follows the pattern established in `agents/unified-research-agent/unified_research_agent.py`, which reduced the system prompt from ~1000 tokens to ~150 tokens while maintaining all essential functionality.

## Requirements

### Requirement 1: Create Feature Branch

**User Story:** As a developer, I want to work on agent optimizations in an isolated feature branch, so that I can safely test and validate changes before merging to main.

#### Acceptance Criteria

1. WHEN starting the optimization work THEN a new Git branch SHALL be created named `feat/optimize-agents`
2. WHEN the branch is created THEN all subsequent work SHALL be committed to this branch
3. WHEN optimizations are complete and tested THEN the branch SHALL be ready for pull request review

### Requirement 2: Optimize Specialized Research Agents

**User Story:** As a platform user, I want all specialized research agents to have the same fast performance as the unified agent, so that I get consistent response times regardless of which agent I use.

#### Acceptance Criteria

1. WHEN optimizing specialized agents THEN the following agents SHALL be updated following the same pattern as `agents/unified-research-agent/unified_research_agent.py`:
   - Drug Profile Analysis Agent (`agents/drug-profile-analysis-agent/drug_agent.py`)
   - Patient Risk Assessment Agent (`agents/patient-risk-assessment-agent/`)
   - Molecular Pathway Mapping Agent (`agents/pathway-mapping-agent/pathway_agent.py`)
   - Cardioprotection Target Agent (`agents/cardioprotection-target-agent/`)
   - Drug Design Hypothesis Agent (`agents/drug-design-hypothesis-agent/`)

2. WHEN applying optimizations THEN each agent SHALL have its system prompt optimized following the unified research agent pattern:
   - Remove verbose explanations and background information
   - Keep only essential domain expertise and guidelines
   - Reduce to 150-250 tokens maximum
   - Maintain all critical functionality

3. WHEN applying optimizations THEN each agent SHALL maintain its domain-specific expertise and tool access

4. WHEN optimizations are complete THEN each agent SHALL follow the same structural pattern and optimization approach as `agents/unified-research-agent/unified_research_agent.py`

### Requirement 3: Optimize Medical Supervisor Agent

**User Story:** As a platform user, I want the medical supervisor agent to coordinate specialized agents efficiently, so that multi-agent workflows complete quickly.

#### Acceptance Criteria

1. WHEN optimizing the supervisor agent THEN the system prompt in `agents/medical-supervisor-agent/supervisor_agent.py` SHALL be reduced while maintaining routing and synthesis capabilities

2. WHEN optimizing the supervisor agent THEN the agent SHALL maintain its ability to coordinate all specialized agents

3. WHEN optimizing the supervisor agent THEN the agent SHALL preserve its synthesis and deduplication logic

4. WHEN optimizations are complete THEN the supervisor agent SHALL have consistent performance with other optimized agents

### Requirement 4: Apply System Prompt Optimization Following Unified Agent Pattern

**User Story:** As a platform operator, I want all agents to use concise system prompts following the unified research agent optimization pattern, so that token usage is minimized and response times are faster.

#### Acceptance Criteria

1. WHEN optimizing system prompts THEN each prompt SHALL follow the same optimization approach used in `agents/unified-research-agent/unified_research_agent.py`

2. WHEN optimizing system prompts THEN each prompt SHALL be reduced to 150-250 tokens maximum (similar to unified agent's ~150 token prompt)

3. WHEN optimizing system prompts THEN the following elements SHALL be removed (as done in unified agent):
   - Verbose explanations and background information
   - Redundant guidelines and instructions
   - Unnecessary formatting and structure
   - Repetitive capability descriptions

4. WHEN optimizing system prompts THEN the following elements SHALL be preserved (as done in unified agent):
   - Core domain expertise description (concise list format)
   - Essential response guidelines (3-4 bullet points maximum)
   - Tool references (where applicable)
   - Critical behavioral instructions

5. WHEN system prompts are optimized THEN each agent SHALL maintain its specialized functionality

### Requirement 5: Maintain Consistent Agent Structure

**User Story:** As a developer, I want all agents to follow the same structural pattern, so that the codebase is maintainable and consistent.

#### Acceptance Criteria

1. WHEN optimizing agents THEN each agent SHALL inherit from `BaseAgent`

2. WHEN optimizing agents THEN each agent SHALL implement the required methods:
   - `get_system_prompt()`
   - `get_agent_name()`
   - `get_model_max_tokens()`
   - `get_model_temperature()`

3. WHEN optimizing agents THEN each agent SHALL use the standard BaseAgent `invoke()` method (no custom overrides unless necessary)

4. WHEN optimizing agents THEN each agent SHALL follow the same initialization pattern as the pathway mapping agent

5. WHEN the medical supervisor agent is optimized THEN it SHALL maintain its custom `_create_strands_agent()` method for agent-as-tools pattern

### Requirement 6: Preserve Agent-Specific Configurations

**User Story:** As a platform operator, I want each agent to maintain its optimal configuration settings, so that performance is maximized for each agent's specific use case.

#### Acceptance Criteria

1. WHEN optimizing agents THEN each agent SHALL maintain appropriate `max_tokens` settings based on response complexity

2. WHEN optimizing agents THEN each agent SHALL maintain appropriate `temperature` settings based on task requirements

3. WHEN the medical supervisor agent is optimized THEN it SHALL maintain its use of Claude Sonnet 3.7 for better instruction following

4. WHEN specialized agents are optimized THEN they SHALL maintain their use of Claude Haiku for cost-effective performance

### Requirement 7: Validate Optimization Results

**User Story:** As a quality assurance engineer, I want to verify that optimizations don't break existing functionality, so that users continue to receive accurate responses.

#### Acceptance Criteria

1. WHEN optimizations are applied THEN each agent file SHALL have no syntax errors

2. WHEN optimizations are applied THEN each agent SHALL initialize successfully

3. WHEN optimizations are applied THEN each agent SHALL maintain its tool access and usage patterns

4. WHEN optimizations are complete THEN the changes SHALL be ready for deployment testing

### Requirement 8: Document Optimization Changes

**User Story:** As a team member, I want clear documentation of what was optimized in each agent, so that I understand the changes and can maintain them in the future.

#### Acceptance Criteria

1. WHEN optimizations are complete THEN a summary document SHALL be created listing all optimized agents

2. WHEN optimizations are complete THEN each agent's optimization SHALL be documented with:
   - Original system prompt token count
   - Optimized system prompt token count
   - Percentage reduction achieved
   - Key changes made

3. WHEN optimizations are complete THEN the documentation SHALL include expected performance improvements

4. WHEN optimizations are complete THEN the documentation SHALL include any agent-specific considerations or notes
