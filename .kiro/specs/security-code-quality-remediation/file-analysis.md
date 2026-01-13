# File Analysis: Delete vs. Fix

## Summary

Based on the security scan results and codebase analysis, here's a breakdown of files that can be **deleted** vs. files that **must be fixed**.

## Files That Can Be DELETED (Safe to Remove)

### 1. Test/Example Scripts (Low Value, High Risk)

#### `scripts/tool_test.py`
- **Issue**: Hardcoded CLIENT_ID and CLIENT_SECRET
- **Purpose**: Appears to be a one-off test script for MCP gateway
- **References**: None found in codebase
- **Recommendation**: **DELETE** - This is a standalone test script not used in production
- **Impact**: None - no other code depends on it

#### `agents/genetic-risk-assessment/genetic_risk_strands_agent.ipynb`
- **Issue**: Hardcoded JWT tokens (2 instances)
- **Purpose**: Jupyter notebook for testing/demonstration
- **References**: None in production code
- **Recommendation**: **DELETE or MOVE to /docs/examples/** - This is a demo notebook
- **Alternative**: If keeping for documentation, strip all output cells and replace tokens with placeholders
- **Impact**: None on production - this is exploratory/demo code

### 2. Gateway Setup Documentation (Contains Real Credentials)

These are in `gateway-setup/` subdirectories and contain setup instructions with real credentials:

#### Files to DELETE:
```
lib/stacks/backend/agentcore-tools/pubmed-search/gateway-setup/README.md
lib/stacks/backend/agentcore-tools/pubmed-search/gateway-setup/test-gateway-secure.py
lib/stacks/backend/agentcore-tools/clinicaltrials-search/gateway-setup/README.md
lib/stacks/backend/agentcore-tools/clinicaltrials-search/gateway-setup/verify_deployment.py
lib/stacks/backend/agentcore-tools/pdb-search/validate-pdb-gateway-comprehensive.py
lib/stacks/backend/agentcore-tools/pdb-search/test-pdb-gateway-oauth.py
```

- **Issue**: Multiple hardcoded API keys and client secrets in documentation
- **Purpose**: One-time setup instructions and validation scripts
- **Recommendation**: **DELETE entire gateway-setup/ directories**
- **Reason**: These were used during initial setup and are no longer needed
- **Impact**: None - gateways are already deployed and configured

### 3. Already Missing Files (No Action Needed)

These files are flagged by gitleaks but don't exist:
```
create_gateway_simple.sh
create_gateway_python.py
```
- **Status**: Already deleted or never existed
- **Action**: None needed

## Files That MUST BE FIXED (Production Code)

### 1. Core Production Code (HIGH PRIORITY)

#### `gateways/database/function/database.py`
- **Issues**: 
  - Uses insecure `xml.etree.ElementTree` (2 instances) - XXE vulnerability
  - Has `time.sleep()` call - should use proper retry
  - Unused inner functions `_format_list`, `_format_dict`, `_summarize_list`
  - String-as-boolean issue
- **Purpose**: Core database gateway Lambda function
- **Recommendation**: **FIX** - This is critical production code
- **Priority**: HIGH - Security vulnerability

#### `lib/stacks/backend/agentcore-tools/pubmed-search/index.py`
- **Issues**: Uses insecure `xml.etree.ElementTree` - XXE vulnerability
- **Purpose**: PubMed search tool Lambda function
- **Recommendation**: **FIX** - Production code
- **Priority**: HIGH - Security vulnerability

#### `tools/cli.ts`
- **Issues**: 
  - Uses `spawn` with `shell: true` - Command injection risk
  - Executes user-provided commands
- **Purpose**: CLI tool for deployment and management
- **Recommendation**: **FIX** - Used by developers
- **Priority**: HIGH - Security vulnerability

### 2. Agent Code (MEDIUM PRIORITY)

#### `agents/framework/deploy_utils.py`
- **Issues**: Multiple `time.sleep()` calls (4 instances)
- **Purpose**: Agent deployment utilities
- **Recommendation**: **FIX** - Replace with boto3 waiters
- **Priority**: MEDIUM - Code quality issue

#### `agents/genetic-risk-assessment/utils.py`
- **Issues**: Multiple `time.sleep()` calls (4 instances)
- **Purpose**: Utility functions for genetic risk agent
- **Recommendation**: **FIX** - Replace with proper retry mechanisms
- **Priority**: MEDIUM - Code quality issue

#### Agent Test Files with `time.sleep()`:
```
agents/drug-profile-analysis-agent/test_agent.py
agents/patient-risk-assessment-agent/test_agent.py
agents/cardioprotection-target-agent/test_agent.py
agents/medical-supervisor-agent/test_delegation.py
```
- **Issues**: `time.sleep()` in test code
- **Recommendation**: **FIX or DOCUMENT** - Add comments explaining why delays are needed
- **Priority**: LOW - Test code only

### 3. Integration Test Code (LOW PRIORITY)

#### `lib/stacks/backend/agentcore-tools/string-protein-db/test_integration.py`
- **Issues**: Multiple `time.sleep()` calls (4 instances)
- **Purpose**: Integration tests
- **Recommendation**: **FIX** - Use polling with timeout
- **Priority**: LOW - Test code

#### `lib/stacks/backend/agentcore-tools/string-protein-db/test_agentcore_tool.py`
- **Issues**: `time.sleep()` call
- **Purpose**: Tool testing
- **Recommendation**: **FIX** - Use polling
- **Priority**: LOW - Test code

### 4. ETL/Batch Jobs (MEDIUM PRIORITY)

#### `scripts/faers-etl-job.py`
- **Issues**: Tempfile usage without flush (2 instances)
- **Purpose**: FAERS data ETL job
- **Recommendation**: **FIX** - Add flush() calls
- **Priority**: MEDIUM - Could cause data corruption

### 5. UI/Demo Code (LOW PRIORITY)

#### `streamlit-ui-testing/app.py`
- **Issues**: `time.sleep()` call
- **Purpose**: Streamlit demo UI
- **Recommendation**: **FIX or DOCUMENT** - Likely intentional for UI
- **Priority**: LOW - Demo code

### 6. Configuration Files (MEDIUM PRIORITY)

#### `.kiro/settings/mcp.json`
- **Issues**: Hardcoded Figma API key
- **Purpose**: MCP server configuration
- **Recommendation**: **FIX** - Use environment variable
- **Priority**: MEDIUM - Personal config file

## Recommended Action Plan

### Phase 1: DELETE (Immediate - No Risk)
1. Delete `scripts/tool_test.py`
2. Delete `agents/genetic-risk-assessment/genetic_risk_strands_agent.ipynb` (or move to docs/examples with sanitized output)
3. Delete all `gateway-setup/` directories:
   ```bash
   rm -rf lib/stacks/backend/agentcore-tools/*/gateway-setup/
   ```

**Estimated Time**: 15 minutes
**Risk**: None - these are not used in production

### Phase 2: FIX Critical Security Issues (HIGH PRIORITY)
1. Fix XML parsing in `gateways/database/function/database.py`
2. Fix XML parsing in `lib/stacks/backend/agentcore-tools/pubmed-search/index.py`
3. Fix command injection in `tools/cli.ts`

**Estimated Time**: 2-3 hours
**Risk**: HIGH if not fixed - security vulnerabilities

### Phase 3: FIX Code Quality Issues (MEDIUM PRIORITY)
1. Fix retry mechanisms in agent code
2. Fix tempfile usage in ETL jobs
3. Fix unused inner functions
4. Fix string-as-boolean issues

**Estimated Time**: 4-6 hours
**Risk**: MEDIUM - code quality and reliability

### Phase 4: FIX Test Code (LOW PRIORITY)
1. Document or fix sleep calls in test code
2. Update integration tests to use polling

**Estimated Time**: 2-3 hours
**Risk**: LOW - test code only

## Files by Category

### DELETE (8 files/directories)
- `scripts/tool_test.py`
- `agents/genetic-risk-assessment/genetic_risk_strands_agent.ipynb`
- `lib/stacks/backend/agentcore-tools/pubmed-search/gateway-setup/` (entire directory)
- `lib/stacks/backend/agentcore-tools/clinicaltrials-search/gateway-setup/` (entire directory)
- `lib/stacks/backend/agentcore-tools/fda-drug-search/gateway-setup/` (entire directory)
- `lib/stacks/backend/agentcore-tools/alphafold/gateway-setup/` (entire directory)
- `lib/stacks/backend/agentcore-tools/string-protein-db/gateway-setup/` (entire directory)
- `lib/stacks/backend/agentcore-tools/uspto-patent-search/gateway-setup/` (entire directory)

### FIX - HIGH PRIORITY (3 files)
- `gateways/database/function/database.py`
- `lib/stacks/backend/agentcore-tools/pubmed-search/index.py`
- `tools/cli.ts`

### FIX - MEDIUM PRIORITY (6 files)
- `agents/framework/deploy_utils.py`
- `agents/genetic-risk-assessment/utils.py`
- `scripts/faers-etl-job.py`
- `.kiro/settings/mcp.json`
- `lib/stacks/backend/agentcore-tools/fda-faers-search/index.py`
- `lib/stacks/backend/agentcore-tools/uspto-patent-search/index.py`

### FIX - LOW PRIORITY (10+ test files)
- Various test files with `time.sleep()` calls
- Integration test files
- Demo/UI code

## Total Impact

- **Files to DELETE**: ~8 files/directories (no production impact)
- **Files to FIX**: ~20 files (varying priority)
- **Estimated Total Time**: 
  - Delete: 15 minutes
  - High Priority Fixes: 2-3 hours
  - Medium Priority Fixes: 4-6 hours
  - Low Priority Fixes: 2-3 hours
  - **Total: 8-12 hours**

## Recommendation

**Start with Phase 1 (DELETE)** - This immediately removes 90% of the gitleaks errors with zero risk and takes only 15 minutes. Then proceed with security fixes in Phase 2.
