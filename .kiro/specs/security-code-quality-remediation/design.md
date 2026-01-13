# Design Document

## Overview

This design addresses critical security vulnerabilities and code quality issues identified across the Target Identification Platform. The remediation strategy focuses on removing hardcoded credentials, implementing secure coding practices, and establishing patterns to prevent future security issues. The design prioritizes immediate security fixes while establishing long-term maintainable patterns.

## Architecture

### Security Layers

```
┌─────────────────────────────────────────────────────────────┐
│                    Application Layer                         │
│  - Python Scripts, Jupyter Notebooks, TypeScript Code       │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│                 Credential Management Layer                  │
│  - AWS Secrets Manager (API Keys, Client Secrets)          │
│  - AWS SSM Parameter Store (Configuration)                  │
│  - Environment Variables (Local Development)                │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│                   Security Scanning Layer                    │
│  - Gitleaks (Pre-commit hooks)                             │
│  - Semgrep (CI/CD pipeline)                                │
│  - .gitignore (Prevention)                                 │
└─────────────────────────────────────────────────────────────┘
```

### File Categories and Remediation Strategy

1. **Production Code** (High Priority)
   - Remove all hardcoded secrets
   - Implement secure credential retrieval
   - Fix all security vulnerabilities

2. **Test/Example Code** (Medium Priority)
   - Use environment variables
   - Document credential requirements
   - Provide example configurations

3. **Documentation** (Medium Priority)
   - Replace real credentials with placeholders
   - Add security best practices
   - Update setup instructions

4. **Obsolete Files** (Low Priority)
   - Identify and remove unused files
   - Archive if needed for reference

## Components and Interfaces

### 1. Credential Management Module

**Purpose**: Centralized credential retrieval for all services

**Interface**:
```python
# Python implementation
class CredentialManager:
    """Secure credential management for AWS services"""
    
    def __init__(self, region: str = "us-west-2"):
        self.secrets_client = boto3.client('secretsmanager', region_name=region)
        self.ssm_client = boto3.client('ssm', region_name=region)
    
    def get_api_key(self, key_name: str) -> str:
        """Retrieve API key from Secrets Manager"""
        
    def get_cognito_credentials(self, pool_id: str, client_id: str) -> dict:
        """Retrieve Cognito credentials and generate token"""
        
    def get_mcp_config(self, gateway_name: str) -> dict:
        """Retrieve MCP gateway configuration"""
```

**TypeScript implementation**:
```typescript
// TypeScript implementation
export class CredentialManager {
    private secretsClient: SecretsManagerClient;
    private ssmClient: SSMClient;
    
    constructor(region: string = "us-west-2") {
        this.secretsClient = new SecretsManagerClient({ region });
        this.ssmClient = new SSMClient({ region });
    }
    
    async getApiKey(keyName: string): Promise<string> {
        // Retrieve API key from Secrets Manager
    }
    
    async getCognitoCredentials(poolId: string, clientId: string): Promise<CognitoCredentials> {
        // Retrieve Cognito credentials
    }
}
```

### 2. Secure XML Parser Module

**Purpose**: Replace all xml.etree.ElementTree usage with defusedxml

**Interface**:
```python
# Secure XML parsing wrapper
from defusedxml import ElementTree as DefusedET

class SecureXMLParser:
    """Secure XML parser that prevents XXE attacks"""
    
    @staticmethod
    def parse_string(xml_string: str) -> DefusedET.Element:
        """Parse XML string securely"""
        return DefusedET.fromstring(xml_string)
    
    @staticmethod
    def parse_file(file_path: str) -> DefusedET.Element:
        """Parse XML file securely"""
        return DefusedET.parse(file_path).getroot()
```

### 3. Retry Mechanism Module

**Purpose**: Replace arbitrary sleep calls with proper retry logic

**Interface**:
```python
from tenacity import retry, stop_after_attempt, wait_exponential

class RetryHandler:
    """Configurable retry mechanism with exponential backoff"""
    
    @staticmethod
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10)
    )
    def retry_with_backoff(func, *args, **kwargs):
        """Execute function with exponential backoff retry"""
        return func(*args, **kwargs)
    
    @staticmethod
    def wait_for_resource(check_func, timeout: int = 60, interval: int = 5):
        """Poll for resource availability with timeout"""
        # Implementation using proper polling
```

### 4. Secure Command Execution Module

**Purpose**: Prevent command injection in CLI tools

**Interface**:
```typescript
export class SecureCommandExecutor {
    /**
     * Execute command securely without shell
     */
    static async execute(command: string, args: string[]): Promise<string> {
        return new Promise((resolve, reject) => {
            const childProcess = spawn(command, args, {
                stdio: 'pipe',
                shell: false,  // Critical: no shell
                env: { ...process.env }
            });
            // Handle output and errors
        });
    }
    
    /**
     * Validate command against whitelist
     */
    static validateCommand(command: string): boolean {
        const allowedCommands = ['npm', 'cdk', 'aws'];
        return allowedCommands.includes(command);
    }
}
```

## Data Models

### Credential Configuration

```typescript
interface CredentialConfig {
    secretName: string;
    region: string;
    type: 'api-key' | 'cognito' | 'oauth';
    cacheTTL?: number;
}

interface CognitoCredentials {
    userPoolId: string;
    clientId: string;
    clientSecret: string;
    accessToken?: string;
    expiresAt?: Date;
}

interface MCPGatewayConfig {
    gatewayId: string;
    gatewayUrl: string;
    authType: 'cognito' | 'iam';
    credentials: CognitoCredentials | IAMCredentials;
}
```

### Security Scan Results

```typescript
interface SecurityIssue {
    file: string;
    line: number;
    severity: 'ERROR' | 'WARNING';
    type: 'gitleaks' | 'semgrep';
    rule: string;
    message: string;
    remediation: string;
}

interface RemediationPlan {
    issues: SecurityIssue[];
    affectedFiles: string[];
    priority: 'high' | 'medium' | 'low';
    estimatedEffort: string;
}
```

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system—essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

### Property 1: No Hardcoded Credentials in Codebase

*For any* file in the repository, scanning with gitleaks should return zero findings for hardcoded API keys, secrets, or JWT tokens.

**Validates: Requirements 1.1, 2.1**

### Property 2: Secure XML Parsing

*For any* XML parsing operation, the system should use defusedxml library instead of standard xml.etree.ElementTree to prevent XXE attacks.

**Validates: Requirements 3.1, 3.2**

### Property 3: Proper Retry Mechanisms

*For any* retry logic in production code, the system should use exponential backoff or AWS waiters instead of arbitrary time.sleep() calls.

**Validates: Requirements 4.1, 4.2**

### Property 4: Secure Child Process Execution

*For any* child process spawn operation, the system should use shell=false and validate all command inputs to prevent command injection.

**Validates: Requirements 8.1, 8.2**

### Property 5: Credential Retrieval from Secure Storage

*For any* API key or secret needed by the application, the system should retrieve it from AWS Secrets Manager or SSM Parameter Store, never from hardcoded values.

**Validates: Requirements 1.2, 1.3**

### Property 6: Temporary File Flush Before Use

*For any* temporary file creation, the system should call flush() or close() before accessing the file path to ensure data is written to disk.

**Validates: Requirements 7.1, 7.2**

### Property 7: Boolean Type Safety

*For any* boolean configuration value, the system should use actual boolean types, not string comparisons like "true" or "false".

**Validates: Requirements 6.1, 6.2**

### Property 8: Inner Function Utilization

*For any* inner function defined within a parent function, the inner function should be called at least once within the parent function's scope.

**Validates: Requirements 5.1, 5.3**

### Property 9: Gitignore Coverage

*For any* file type that may contain secrets (*.env, *.pem, *.key, *credentials*), the .gitignore file should include patterns to exclude them from version control.

**Validates: Requirements 10.1, 10.2**

### Property 10: Documentation Placeholder Credentials

*For any* documentation file containing example code with credentials, the credentials should be placeholder values (e.g., "YOUR_API_KEY_HERE") not real values.

**Validates: Requirements 1.4, 9.3**

## Error Handling

### Credential Retrieval Errors

```python
class CredentialRetrievalError(Exception):
    """Raised when credentials cannot be retrieved"""
    pass

def get_api_key_safe(key_name: str) -> Optional[str]:
    """Safely retrieve API key with error handling"""
    try:
        return credential_manager.get_api_key(key_name)
    except ClientError as e:
        logger.error(f"Failed to retrieve API key {key_name}: {e}")
        raise CredentialRetrievalError(f"Cannot access {key_name}")
    except Exception as e:
        logger.error(f"Unexpected error retrieving {key_name}: {e}")
        return None
```

### XML Parsing Errors

```python
def parse_xml_safe(xml_content: str) -> Optional[DefusedET.Element]:
    """Safely parse XML with error handling"""
    try:
        return SecureXMLParser.parse_string(xml_content)
    except DefusedET.ParseError as e:
        logger.error(f"XML parsing error: {e}")
        return None
    except Exception as e:
        logger.error(f"Unexpected XML parsing error: {e}")
        return None
```

### Command Execution Errors

```typescript
async function executeCommandSafe(command: string, args: string[]): Promise<string> {
    try {
        if (!SecureCommandExecutor.validateCommand(command)) {
            throw new Error(`Command not allowed: ${command}`);
        }
        return await SecureCommandExecutor.execute(command, args);
    } catch (error) {
        logger.error(`Command execution failed: ${error}`);
        throw new CommandExecutionError(`Failed to execute ${command}`);
    }
}
```

## Testing Strategy

### Unit Testing

**Credential Management Tests**:
- Test credential retrieval from Secrets Manager
- Test credential caching and expiration
- Test error handling for missing credentials
- Test Cognito token generation and refresh

**XML Parsing Tests**:
- Test secure XML parsing with valid input
- Test XXE attack prevention
- Test error handling for malformed XML
- Test large XML document handling

**Retry Mechanism Tests**:
- Test exponential backoff behavior
- Test maximum retry limits
- Test timeout handling
- Test AWS waiter integration

**Command Execution Tests**:
- Test command validation against whitelist
- Test shell=false enforcement
- Test input sanitization
- Test error handling for failed commands

### Integration Testing

**End-to-End Credential Flow**:
- Test application startup with credential retrieval
- Test credential rotation without downtime
- Test multi-region credential access
- Test credential caching across requests

**Security Scanning Integration**:
- Test gitleaks pre-commit hook
- Test semgrep in CI/CD pipeline
- Test automated issue reporting
- Test remediation verification

### Property-Based Testing

**Property Test 1: No Credentials in Files**
```python
from hypothesis import given, strategies as st
import subprocess

@given(st.sampled_from(get_all_code_files()))
def test_no_hardcoded_credentials(file_path):
    """Property: No file should contain hardcoded credentials"""
    result = subprocess.run(
        ['gitleaks', 'detect', '--no-git', '-f', file_path],
        capture_output=True
    )
    assert result.returncode == 0, f"Credentials found in {file_path}"
```

**Property Test 2: XML Parsing Uses Defusedxml**
```python
@given(st.text())
def test_xml_parsing_security(xml_content):
    """Property: All XML parsing should use defusedxml"""
    # Verify defusedxml is used, not standard library
    import sys
    assert 'xml.etree.ElementTree' not in sys.modules
    assert 'defusedxml.ElementTree' in sys.modules
```

**Property Test 3: Retry Logic Uses Proper Mechanisms**
```python
@given(st.functions())
def test_no_arbitrary_sleeps(function_code):
    """Property: Production code should not use time.sleep for retries"""
    source = inspect.getsource(function_code)
    if 'time.sleep' in source:
        # Verify it's in test code or properly documented
        assert 'test_' in function_code.__name__ or '# Intentional delay' in source
```

### Testing Framework Configuration

**Python Testing**:
- pytest for unit tests
- hypothesis for property-based tests
- pytest-cov for coverage reporting
- Target: 80% code coverage for security-critical modules

**TypeScript Testing**:
- Jest for unit tests
- fast-check for property-based tests
- ts-jest for TypeScript support
- Target: 80% code coverage for CLI tools

**Security Testing**:
- gitleaks for secret scanning
- semgrep for code quality
- bandit for Python security issues
- eslint-plugin-security for TypeScript

## Implementation Phases

### Phase 1: Immediate Security Fixes (High Priority)

1. Remove all hardcoded API keys and JWT tokens
2. Implement credential retrieval from AWS services
3. Replace insecure XML parsing with defusedxml
4. Fix command injection vulnerabilities in CLI tools

### Phase 2: Code Quality Improvements (Medium Priority)

1. Replace arbitrary sleep calls with proper retry mechanisms
2. Remove unused inner functions
3. Fix string-as-boolean issues
4. Fix tempfile usage without flush

### Phase 3: Prevention and Automation (Medium Priority)

1. Configure pre-commit hooks for gitleaks
2. Add semgrep to CI/CD pipeline
3. Update .gitignore for comprehensive coverage
4. Create security documentation

### Phase 4: Cleanup and Documentation (Low Priority)

1. Identify and remove obsolete files
2. Update documentation with security best practices
3. Create credential management guide
4. Add security testing examples

## File-Specific Remediation Plan

### Files with Hardcoded Credentials (Gitleaks Errors)

| File | Issue | Remediation |
|------|-------|-------------|
| `scripts/tool_test.py` | Hardcoded CLIENT_ID, CLIENT_SECRET | Use environment variables or AWS Secrets Manager |
| `agents/genetic-risk-assessment/genetic_risk_strands_agent.ipynb` | Hardcoded JWT tokens | Generate tokens dynamically from Cognito |
| `.kiro/settings/mcp.json` | Hardcoded Figma API key | Use environment variable reference |
| `lib/stacks/backend/agentcore-tools/*/README.md` | Example credentials | Replace with placeholders |
| `lib/stacks/backend/agentcore-tools/*/test-*.py` | Test credentials | Use environment variables |

### Files with XML Parsing Issues (Semgrep Errors)

| File | Issue | Remediation |
|------|-------|-------------|
| `gateways/database/function/database.py` | Uses xml.etree.ElementTree | Replace with defusedxml.ElementTree |
| `lib/stacks/backend/agentcore-tools/pubmed-search/index.py` | Uses xml.etree.ElementTree | Replace with defusedxml.ElementTree |

### Files with Arbitrary Sleep Calls (Semgrep Errors)

| File | Issue | Remediation |
|------|-------|-------------|
| `agents/framework/deploy_utils.py` | Multiple time.sleep() calls | Use boto3 waiters or exponential backoff |
| `agents/genetic-risk-assessment/utils.py` | Multiple time.sleep() calls | Use proper retry mechanisms |
| `lib/stacks/backend/agentcore-tools/string-protein-db/test_integration.py` | time.sleep() in tests | Document necessity or use polling |
| `gateways/database/function/database.py` | time.sleep() in production | Use exponential backoff |

### Files with Command Injection Risk (Semgrep Errors)

| File | Issue | Remediation |
|------|-------|-------------|
| `tools/cli.ts` | spawn with shell: true | Change to shell: false and validate inputs |

### Files with Other Issues

| File | Issue | Remediation |
|------|-------|-------------|
| `gateways/database/function/database.py` | Unused inner functions | Remove or use the functions |
| `gateways/database/function/database.py` | String-as-boolean | Convert to proper boolean checks |
| `scripts/faers-etl-job.py` | Tempfile without flush | Add flush() before using file path |

### Obsolete Files to Review

| File | Status | Action |
|------|--------|--------|
| `create_gateway_simple.sh` | Not found, no references | Already removed or never existed |
| `create_gateway_python.py` | Not found, no references | Already removed or never existed |

## Dependencies

### New Python Dependencies

```txt
# requirements.txt additions
defusedxml==0.7.1          # Secure XML parsing
tenacity==8.2.3            # Retry mechanisms with exponential backoff
python-dotenv==1.0.0       # Environment variable management
```

### New TypeScript Dependencies

```json
{
  "devDependencies": {
    "eslint-plugin-security": "^2.1.0",
    "@types/node": "^20.0.0"
  }
}
```

### AWS SDK Requirements

- boto3 >= 1.28.0 (for Secrets Manager and SSM)
- @aws-sdk/client-secrets-manager >= 3.0.0
- @aws-sdk/client-ssm >= 3.0.0

## Security Best Practices

### Credential Management

1. **Never commit credentials** to version control
2. **Use AWS Secrets Manager** for API keys and secrets
3. **Use SSM Parameter Store** for configuration values
4. **Rotate credentials regularly** (90-day maximum)
5. **Use IAM roles** when possible instead of credentials

### Code Security

1. **Use defusedxml** for all XML parsing
2. **Validate all inputs** before processing
3. **Use parameterized queries** for database access
4. **Avoid shell=true** in subprocess calls
5. **Implement proper error handling** without exposing sensitive data

### Development Workflow

1. **Run gitleaks** before every commit
2. **Run semgrep** in CI/CD pipeline
3. **Review security scan results** before merging
4. **Document security decisions** in code comments
5. **Keep dependencies updated** for security patches

## Monitoring and Alerting

### Security Monitoring

- CloudWatch Logs for credential access patterns
- AWS CloudTrail for Secrets Manager access
- Failed authentication attempt tracking
- Unusual API key usage patterns

### Automated Scanning

- Daily gitleaks scans of entire repository
- Semgrep scans on every pull request
- Dependency vulnerability scanning with Dependabot
- Container image scanning for Lambda functions

### Incident Response

1. **Immediate**: Rotate compromised credentials
2. **Short-term**: Audit access logs for unauthorized use
3. **Medium-term**: Review and update security policies
4. **Long-term**: Implement additional preventive controls
