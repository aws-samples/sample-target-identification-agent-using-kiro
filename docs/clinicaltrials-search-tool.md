# ClinicalTrials Search Tool

## Overview

The ClinicalTrials Search Tool provides AI agents with comprehensive access to clinical trial data from ClinicalTrials.gov. This tool enables agents to search for clinical trials by various criteria and retrieve detailed information about specific studies, supporting drug discovery and development workflows.

## Key Features

- **Comprehensive Search**: Search clinical trials by condition, intervention, location, sponsor, and other criteria
- **Detailed Study Information**: Retrieve complete study details including eligibility criteria, interventions, and outcomes
- **Multi-Agent Integration**: Designed to support the Target Identification Platform's multi-agent workflow
- **Real-time Data**: Direct integration with ClinicalTrials.gov API v2 for up-to-date information
- **Error Handling**: Robust error handling and retry mechanisms for reliable operation

## Tool Functions

### 1. search_trials

Search ClinicalTrials.gov for clinical trials by various criteria.

**Parameters:**

- `condition` (optional): Medical condition or disease being studied
    - Examples: "breast cancer", "heart failure", "diabetes", "cardiotoxicity"
- `intervention` (optional): Therapeutic intervention or treatment being studied
    - Examples: "trastuzumab", "Herceptin", "immunotherapy", "targeted therapy"
- `title` (optional): Keywords to search in study titles
    - Examples: "HER2 positive", "cardioprotection", "biomarker"
- `outcome` (optional): Primary or secondary outcome measures
    - Examples: "overall survival", "cardiac function", "safety"
- `location` (optional): Geographic location of the study
    - Examples: "United States", "California", "Mayo Clinic"
- `sponsor` (optional): Study sponsor organization
    - Examples: "Genentech", "National Cancer Institute", "Pfizer"
- `lead_sponsor` (optional): Lead sponsor organization
    - Examples: "Roche", "NIH", "University of California"
- `study_id` (optional): Specific study identifier or NCT number
    - Examples: "NCT01234567"
- `patient` (optional): Patient population characteristics
    - Examples: "adult", "pediatric", "elderly"
- `limit` (optional): Maximum number of results to return (1-100, default: 10)

**Example Usage:**

```json
{
    "condition": "breast cancer",
    "intervention": "trastuzumab",
    "limit": 20
}
```

**Response Format:**
Returns a JSON array of clinical trials with the following information:

- NCT ID
- Study title
- Overall status
- Study phase
- Start and completion dates
- Interventions
- Lead sponsor

### 2. get_trial_details

Get detailed information about a specific clinical trial using its NCT identifier.

**Parameters:**

- `nctId` (required): NCT identifier for the clinical trial
    - Examples: "NCT01234567", "NCT02345678"

**Example Usage:**

```json
{
    "nctId": "NCT01234567"
}
```

**Response Format:**
Returns detailed study information including:

- Study summary and detailed description
- Phase and study type
- Conditions being studied
- Detailed intervention information
- Primary and secondary outcomes
- Eligibility criteria
- Sponsor and collaborator information
- Study timeline

## Integration with Target Identification Platform

The ClinicalTrials Search Tool is specifically designed to support the Target Identification Platform's multi-agent workflow:

### Agent 1: Drug Profile Analysis Agent

- **Use Case**: Search for clinical trials involving specific drugs
- **Benefit**: Analyze safety and efficacy data from trial results
- **Example**: Find all trials testing trastuzumab to understand its clinical profile

### Agent 2: Patient Risk Assessment Agent

- **Use Case**: Find trials with specific patient populations
- **Benefit**: Analyze eligibility criteria and patient characteristics
- **Example**: Identify trials that excluded patients with cardiac conditions

### Agent 5: Drug Design Hypothesis Agent

- **Use Case**: Search for trials testing similar therapeutic approaches
- **Benefit**: Analyze intervention strategies and outcomes
- **Example**: Find trials with novel HER2-targeting approaches

## Technical Implementation

### API Integration

- **Base URL**: `https://clinicaltrials.gov/api/v2/studies`
- **API Version**: ClinicalTrials.gov API v2
- **Rate Limiting**: Configurable timeout and retry mechanisms
- **Error Handling**: Comprehensive error handling for API failures

### AWS Lambda Function

- **Runtime**: Python 3.9+
- **Memory**: 1024 MB
- **Timeout**: 5 minutes
- **VPC**: Optional VPC integration for enhanced security

### Environment Variables

- `LOG_LEVEL`: Logging level (default: INFO)
- `CLINICALTRIALS_API_BASE_URL`: ClinicalTrials.gov API base URL
- `REQUEST_TIMEOUT`: API request timeout in seconds (default: 30)
- `MAX_RETRIES`: Maximum number of retry attempts (default: 3)

## Usage Examples

### Example 1: Search for Breast Cancer Trials with Trastuzumab

```json
{
    "function": "search_trials",
    "parameters": {
        "condition": "breast cancer",
        "intervention": "trastuzumab",
        "limit": 10
    }
}
```

### Example 2: Find Cardiotoxicity Studies

```json
{
    "function": "search_trials",
    "parameters": {
        "condition": "cardiotoxicity",
        "title": "cardiac safety",
        "limit": 15
    }
}
```

### Example 3: Get Detailed Information for a Specific Trial

```json
{
    "function": "get_trial_details",
    "parameters": {
        "nctId": "NCT01234567"
    }
}
```

### Example 4: Search by Sponsor

```json
{
    "function": "search_trials",
    "parameters": {
        "sponsor": "Genentech",
        "condition": "cancer",
        "limit": 25
    }
}
```

## Error Handling

The tool implements comprehensive error handling:

1. **API Errors**: Handles HTTP errors and API rate limiting
2. **Parameter Validation**: Validates required parameters and formats
3. **Timeout Handling**: Configurable timeouts with retry logic
4. **Data Parsing**: Robust parsing of API responses with fallback values

## Testing

### Test Suite

Use the provided test script to validate functionality:

```bash
cd lib/stacks/backend/agentcore-tools/clinicaltrials-search
python test_clinicaltrials_tool.py
```

The test script validates:

- Basic search functionality
- Detailed study retrieval
- Error handling scenarios
- Parameter validation

### Example Usage Script

The tool includes a comprehensive example usage script that demonstrates real-world scenarios:

```bash
cd lib/stacks/backend/agentcore-tools/clinicaltrials-search
python example_usage.py
```

**Example Scenarios Included:**

1. **Breast Cancer with Trastuzumab**: Search for breast cancer trials testing trastuzumab
    - Demonstrates condition and intervention-based search
    - Shows structured result parsing and display

2. **Cardiotoxicity Studies**: Find trials focused on cardiac safety
    - Illustrates safety-focused research queries
    - Shows title-based search capabilities

3. **Sponsor-Based Search**: Find trials by pharmaceutical companies
    - Demonstrates sponsor portfolio analysis
    - Shows competitive intelligence use cases

4. **Detailed Trial Information**: Get comprehensive trial details
    - Shows how to retrieve detailed study information
    - Demonstrates NCT ID-based queries

**Key Features of Example Script:**

- **Real API Integration**: Uses actual ClinicalTrials.gov API calls
- **Structured Output**: Pretty-printed JSON results with key information highlighted
- **Error Handling**: Demonstrates proper error handling and recovery
- **Multiple Search Patterns**: Shows various search parameter combinations
- **Agent Integration Examples**: Simulates different agent use cases (drug-profile-agent, patient-risk-agent, drug-design-agent)

**Example Output Format:**

```
Example 1: Searching for breast cancer trials with trastuzumab
------------------------------------------------------------
Found 3 trials:

1. A Study of Trastuzumab in HER2-Positive Breast Cancer
   NCT ID: NCT01234567
   Status: Recruiting
   Phase: Phase 3
   Sponsor: Genentech, Inc.
```

The example script serves as both a testing tool and integration guide for developers working with the ClinicalTrials Search Tool.

## Deployment

The tool is deployed as part of the Target Identification Platform's backend infrastructure:

1. **CDK Stack**: Defined in `agentcore-clinicaltrials-tool.ts`
2. **Lambda Function**: Deployed with proper IAM permissions
3. **Agentcore Integration**: Automatically configured with Amazon Bedrock Agentcore Gateway
4. **Monitoring**: CloudWatch logs and metrics enabled

### Gateway Setup and Verification

The ClinicalTrials tool includes comprehensive gateway setup and verification scripts:

#### Gateway Setup (`gateway-setup/setup_gateway.py`)

- **Automated Lambda Discovery**: Multi-tier Lambda function ARN discovery
- **Cognito JWT Authorization**: Secure gateway access with JWT token validation
- **SSM Parameter Storage**: Gateway configuration persistence
- **Integration Test Support**: Parallel test and production deployments

#### Deployment Verification (`gateway-setup/verify_deployment.py`)

The verification script validates all deployment components:

1. **Lambda Function Validation**:
    - Confirms function exists with correct name (`agentcore-clinicaltrials-search-tool-test`)
    - Validates runtime, memory, and timeout configuration
    - Checks required environment variables (`LOG_LEVEL`, `CLINICALTRIALS_API_BASE_URL`, `REQUEST_TIMEOUT`, `MAX_RETRIES`)

2. **IAM Role Verification**:
    - Validates required IAM role (`mcp-lambda-example-agentcore-gateways`) exists
    - Confirms proper assume role policies for AgentCore integration

3. **SSM Parameter Validation**:
    - Confirms gateway configuration stored in `LambdaMcpServer-ClinicalTrials-Gateway`
    - Validates gateway ID and URL are properly saved

4. **Gateway Accessibility Testing**:
    - Tests gateway endpoint connectivity
    - Validates proper authentication requirements (expects 401/403 responses)
    - Confirms secure endpoint configuration

#### Secure Gateway Testing (`gateway-setup/test-gateway-secure.py`)

Production-ready testing with:

- **Cognito OAuth Authentication**: Environment variable-based credential management
- **Comprehensive Tool Validation**: Tests both `search_trials` and `get_trial_details` functions
- **Real-world Scenarios**: Actual ClinicalTrials.gov API integration testing
- **Detailed Result Analysis**: Structured output with trial information and statistics

### Deployment Process

```bash
# Navigate to gateway setup directory
cd lib/stacks/backend/agentcore-tools/clinicaltrials-search/gateway-setup

# Deploy infrastructure via CDK
cdk deploy --all

# Set up the gateway
python setup_gateway.py

# Verify deployment
python verify_deployment.py

# Test gateway functionality (requires credentials)
export COGNITO_CLIENT_SECRET="your-client-secret"
python test-gateway-secure.py
```

### Verification Output

The verification script provides comprehensive reporting:

```
🚀 ClinicalTrials AgentCore Gateway Deployment Verification
============================================================

🔍 Checking Lambda function...
✅ Lambda function found: agentcore-clinicaltrials-search-tool-test
   ARN: arn:aws:lambda:us-east-1:123456789012:function:agentcore-clinicaltrials-search-tool-test
   Runtime: python3.9
   Memory: 1024 MB
   Timeout: 300 seconds

🔍 Checking IAM role...
✅ IAM role found: mcp-lambda-example-agentcore-gateways

🔍 Checking SSM parameters...
✅ Gateway SSM parameter found:
   Gateway ID: gateway-12345678-abcd-efgh-ijkl-123456789012
   Gateway URL: https://gateway-id.bedrock-agentcore.us-east-1.amazonaws.com

🔍 Checking gateway accessibility...
✅ Gateway endpoint is accessible (authentication required)

📊 VERIFICATION SUMMARY
============================================================
✅ Lambda Function
✅ IAM Role
✅ SSM Parameters
✅ Gateway Accessibility

📈 Overall Status: 4/4 checks passed

🎉 All verification checks passed!
   Your ClinicalTrials gateway is ready for use.
```

## Best Practices

1. **Search Optimization**: Use specific search terms to get more relevant results
2. **Result Limiting**: Use appropriate limits to avoid overwhelming responses
3. **Error Handling**: Always handle potential API failures gracefully
4. **Caching**: Consider caching frequently accessed trial data
5. **Rate Limiting**: Respect API rate limits and implement backoff strategies

## Troubleshooting

### Common Deployment Issues

1. **Lambda Function Not Found**:
    - Ensure CDK stack is deployed: `cdk deploy --all`
    - Check function name matches expected pattern
    - Verify AWS credentials and region (us-east-1)

2. **IAM Role Missing**:
    - Create the required IAM role using the FDA gateway setup script:

    ```bash
    cd ../fda-drug-search/gateway-setup/
    python create-iam-role.py
    ```

3. **Gateway Accessibility Issues**:
    - Verify gateway URL in SSM parameter
    - Check Cognito User Pool configuration
    - Ensure proper JWT authorization setup

4. **Authentication Failures**:
    - Set `COGNITO_CLIENT_SECRET` environment variable
    - Verify client ID and secret are correct
    - Check Cognito User Pool permissions

### Verification Script Troubleshooting

The `verify_deployment.py` script provides detailed error messages and suggestions:

- **Missing Environment Variables**: Lists required variables and their purposes
- **Permission Issues**: Provides specific IAM policy requirements
- **Network Connectivity**: Tests gateway endpoint accessibility
- **Configuration Validation**: Confirms all components are properly configured

### Testing Issues

1. **API Rate Limiting**:
    - Implement exponential backoff
    - Use appropriate request timeouts
    - Monitor API usage patterns

2. **Response Parsing Errors**:
    - Check API response format changes
    - Validate JSON structure
    - Handle missing or null fields gracefully

3. **Gateway Integration Issues**:
    - Verify tool naming conventions (use `clinicaltrials-target___` prefix)
    - Check gateway target configuration
    - Validate tool schema in `tools-list.json`

## Future Enhancements

Potential improvements for the tool:

- Advanced filtering and sorting options
- Integration with other clinical databases
- Caching layer for frequently accessed trials
- Enhanced data visualization capabilities
- Real-time trial status monitoring
