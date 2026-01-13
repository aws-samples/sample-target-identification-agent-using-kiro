# Implementation Plan

## Overview

This implementation plan addresses the remaining security vulnerabilities and code quality issues after successfully deleting unnecessary files. The focus is on fixing production code with actual security risks and improving code quality in critical paths.

## Task List

- [x] 1. Fix Critical Security Vulnerabilities (HIGH PRIORITY)
  - Replace insecure XML parsing with defusedxml
  - Fix command injection vulnerability in CLI tool
  - _Requirements: 3.1, 3.2, 8.1, 8.2_

- [x] 1.1 Install and configure defusedxml library
  - Add `defusedxml==0.7.1` to requirements.txt files
  - Add `tenacity==8.2.3` for retry mechanisms
  - Verify installation in Lambda layers
  - _Requirements: 3.4_

- [x] 1.2 Fix XML parsing in database gateway Lambda
  - Replace `xml.etree.ElementTree` with `defusedxml.ElementTree` in `gateways/database/function/database.py`
  - Update all XML parsing calls (2 instances at lines ~4701, ~4779)
  - Test with sample XML data to ensure functionality preserved
  - _Requirements: 3.1, 3.2_

- [x] 1.3 Fix XML parsing in PubMed search tool
  - Replace `xml.etree.ElementTree` with `defusedxml.ElementTree` in `lib/stacks/backend/agentcore-tools/pubmed-search/index.py`
  - Update import statement at line 10
  - Test PubMed search functionality
  - _Requirements: 3.1, 3.2_

- [x] 1.4 Fix command injection in CLI tool
  - Change `spawn` calls to use `shell: false` in `tools/cli.ts`
  - Update executeCommand function at line 88
  - Implement command validation whitelist
  - Test all CLI commands to ensure they still work
  - _Requirements: 8.1, 8.2, 8.3_

- [x] 2. Fix Code Quality Issues in Production Code (MEDIUM PRIORITY)
  - Replace arbitrary sleep calls with proper retry mechanisms
  - Fix tempfile usage
  - Remove unused inner functions
  - Fix string-as-boolean issues
  - _Requirements: 4.1, 4.2, 5.1, 6.1, 7.1_

- [x] 2.1 Create retry utility module
  - Create `agents/framework/retry_utils.py` with exponential backoff
  - Implement RetryHandler class using tenacity library
  - Add AWS waiter wrapper functions
  - _Requirements: 4.1, 4.2_

- [ ]* 2.2 Write unit tests for retry utility
  - Test exponential backoff behavior
  - Test maximum retry limits
  - Test timeout handling
  - _Requirements: 4.1_

- [x] 2.3 Replace sleep calls in agent deployment utilities
  - Update `agents/framework/deploy_utils.py` (4 instances at lines 84, 214, 317)
  - Replace `time.sleep()` with boto3 waiters for AWS resources
  - Use exponential backoff for polling operations
  - _Requirements: 4.1, 4.2_

- [x] 2.4 Replace sleep calls in genetic risk assessment utils
  - Update `agents/genetic-risk-assessment/utils.py` (4 instances at lines 308, 403, 500, 584)
  - Replace with proper retry mechanisms
  - _Requirements: 4.1, 4.2_

- [x] 2.5 Replace sleep call in database gateway
  - Update `gateways/database/function/database.py` (lines 4695, 4725)
  - Replace with exponential backoff retry
  - _Requirements: 4.1, 4.2_

- [x] 2.6 Fix tempfile usage in FAERS ETL job
  - Update `scripts/faers-etl-job.py` (lines 205, 235)
  - Add `flush()` calls before accessing temp file paths
  - Test ETL job to ensure data integrity
  - _Requirements: 7.1, 7.2_

- [x] 2.7 Remove unused inner functions in database gateway
  - Remove or use `_format_list`, `_format_dict`, `_summarize_list` in `gateways/database/function/database.py` (lines 392, 409, 424)
  - Refactor if functions are needed
  - _Requirements: 5.1, 5.3_

- [x] 2.8 Fix string-as-boolean issue in database gateway
  - Update `gateways/database/function/database.py` (line 812)
  - Convert string comparisons to proper boolean checks
  - _Requirements: 6.1, 6.2_

- [x] 3. Update Configuration and Documentation (MEDIUM PRIORITY)
  - Fix MCP configuration
  - Update .gitignore
  - Add security documentation
  - _Requirements: 1.5, 10.1, 10.2_

- [x] 3.1 Fix MCP configuration file
  - Update `.kiro/settings/mcp.json` to use environment variable for Figma API key
  - Replace hardcoded key with `${FIGMA_API_KEY}` reference
  - Document environment variable setup
  - _Requirements: 1.5_

- [x] 3.2 Update .gitignore for comprehensive coverage
  - Add patterns for credential files (*.pem, *.key, *credentials*)
  - Add patterns for environment files (.env, .env.*)
  - Add patterns for Jupyter notebook outputs (*.ipynb with outputs)
  - Add patterns for temporary files
  - _Requirements: 10.1, 10.2, 10.3_

- [x] 3.3 Create security documentation
  - Create `docs/SECURITY.md` with credential management guidelines
  - Document secure coding practices
  - Add examples of proper credential retrieval
  - _Requirements: 1.2, 3.1, 8.1_

- [ ] 4. Configure Security Scanning (MEDIUM PRIORITY)
  - Set up pre-commit hooks
  - Configure CI/CD scanning
  - _Requirements: 10.4_

- [ ] 4.1 Configure gitleaks pre-commit hook
  - Create `.pre-commit-config.yaml` with gitleaks
  - Test pre-commit hook with sample commits
  - Document setup for team members
  - _Requirements: 10.4_

- [ ] 4.2 Add semgrep to CI/CD pipeline
  - Update `.gitlab-ci.yml` or GitHub Actions workflow
  - Configure semgrep rules for Python and TypeScript
  - Set up automated issue reporting
  - _Requirements: 10.4_

- [ ] 5. Checkpoint - Verify all security issues resolved
  - Run gitleaks scan on entire repository
  - Run semgrep scan on entire repository
  - Verify zero critical security findings
  - Document any remaining low-priority issues

- [ ] 6. Test Code Improvements (LOW PRIORITY - OPTIONAL)
  - Document or fix sleep calls in test files
  - Update integration tests
  - _Requirements: 4.3, 4.4_

- [ ]* 6.1 Document sleep calls in agent test files
  - Add comments explaining delays in `agents/*/test_agent.py` files
  - Verify delays are necessary for test stability
  - _Requirements: 4.3_

- [ ]* 6.2 Update integration test retry mechanisms
  - Update `lib/stacks/backend/agentcore-tools/string-protein-db/test_integration.py`
  - Replace sleep with polling and timeout
  - _Requirements: 4.3, 4.4_

- [ ]* 6.3 Update other test files with sleep calls
  - Review and update remaining test files
  - Use polling where appropriate
  - Document intentional delays
  - _Requirements: 4.3_

## Implementation Notes

### Priority Levels

- **HIGH PRIORITY**: Security vulnerabilities that could be exploited
- **MEDIUM PRIORITY**: Code quality issues that affect reliability and maintainability
- **LOW PRIORITY**: Test code improvements (marked with * as optional)

### Testing Strategy

After each major change:
1. Run unit tests for the affected module
2. Run integration tests if available
3. Test manually with sample data
4. Run security scans to verify fix

### Rollback Plan

- Keep backups of modified files
- Test changes in development environment first
- Deploy to staging before production
- Monitor CloudWatch logs for errors after deployment

### Estimated Effort

- Task 1 (Critical Security): 3-4 hours
- Task 2 (Code Quality): 4-6 hours
- Task 3 (Configuration): 2-3 hours
- Task 4 (Security Scanning): 2-3 hours
- Task 5 (Checkpoint): 1 hour
- Task 6 (Test Code): 2-3 hours (optional)

**Total**: 14-20 hours (11-17 hours without optional tasks)

## Success Criteria

- [ ] Zero gitleaks errors in repository
- [ ] Zero critical semgrep errors in production code
- [ ] All production Lambda functions use defusedxml
- [ ] CLI tool uses secure command execution
- [ ] All production code uses proper retry mechanisms
- [ ] Pre-commit hooks configured and tested
- [ ] Security documentation created
- [ ] All tests passing after changes
