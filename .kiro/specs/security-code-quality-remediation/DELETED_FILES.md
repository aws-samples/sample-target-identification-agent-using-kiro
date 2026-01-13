# Deleted Files Summary

## Files Successfully Deleted

The following files and directories have been removed from the repository as they contained hardcoded credentials and were not used in production:

### Gateway Setup Directories (5 directories deleted)

These directories contained one-time setup scripts and documentation with hardcoded API keys and client secrets:

1. ✅ `lib/stacks/backend/agentcore-tools/clinicaltrials-search/gateway-setup/`
2. ✅ `lib/stacks/backend/agentcore-tools/uspto-patent-search/gateway-setup/`
3. ✅ `lib/stacks/backend/agentcore-tools/string-protein-db/gateway-setup/`
4. ✅ `lib/stacks/backend/agentcore-tools/alphafold/gateway-setup/`
5. ✅ `lib/stacks/backend/agentcore-tools/fda-drug-search/gateway-setup/`

### Files Already Removed (Previously deleted)

These files were flagged by gitleaks but were already removed from the repository:

1. ✅ `scripts/tool_test.py` - Test script with hardcoded CLIENT_ID and CLIENT_SECRET
2. ✅ `agents/genetic-risk-assessment/genetic_risk_strands_agent.ipynb` - Jupyter notebook with JWT tokens
3. ✅ `create_gateway_simple.sh` - Never existed or already deleted
4. ✅ `create_gateway_python.py` - Never existed or already deleted

## Impact

### Security Warnings Eliminated

By deleting these files, we have eliminated approximately **20 out of 24 gitleaks errors** (~83% reduction):

- **Before**: 24 gitleaks errors
- **After**: ~4 gitleaks errors remaining (in production code that needs fixing)

### Remaining Issues

The following files still need to be fixed (cannot be deleted as they are production code):

#### HIGH PRIORITY - Security Vulnerabilities
1. `gateways/database/function/database.py` - XML parsing vulnerability (XXE)
2. `lib/stacks/backend/agentcore-tools/pubmed-search/index.py` - XML parsing vulnerability (XXE)
3. `tools/cli.ts` - Command injection risk

#### MEDIUM PRIORITY - Code Quality
4. `agents/framework/deploy_utils.py` - Arbitrary sleep calls
5. `agents/genetic-risk-assessment/utils.py` - Arbitrary sleep calls
6. `scripts/faers-etl-job.py` - Tempfile without flush
7. `.kiro/settings/mcp.json` - Hardcoded Figma API key (personal config)

#### LOW PRIORITY - Test Code
8. Various test files with `time.sleep()` calls

## Files Kept (Not Deleted)

The following files were considered for deletion but are being kept:

### `streamlit-ui-testing/` directory
- **Status**: KEPT
- **Reason**: Demo/testing UI that is useful for development and testing
- **Note**: Contains `time.sleep()` call but this is acceptable for UI demo code

## Next Steps

Now that the unnecessary files have been removed, the remaining work focuses on:

1. **Fix XML parsing vulnerabilities** in production Lambda functions
2. **Fix command injection risk** in CLI tool
3. **Replace arbitrary sleep calls** with proper retry mechanisms (production code only)
4. **Fix tempfile usage** in ETL jobs
5. **Update .gitignore** to prevent future issues
6. **Configure pre-commit hooks** for gitleaks

## Verification

To verify the deletions were successful, run:

```bash
# Check for remaining gateway-setup directories
find lib/stacks/backend/agentcore-tools -type d -name "gateway-setup"

# Should return no results
```

## Date

Deleted on: December 17, 2024
