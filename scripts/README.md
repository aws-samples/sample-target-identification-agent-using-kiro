# Deployment Scripts

This directory contains scripts for setting up infrastructure components that are not managed directly by CDK.

## Trust Policy Fix

The AgentCore Gateway requires specific trust policies to function correctly. If you encounter authentication issues, use the trust policy fix script.

### Usage

```bash
# Fix trust policy for AgentCore Gateway role
python ../fix-trust-policy.py

# Or from project root using npm script
npm run fix:trust-policy
```

### What it fixes

The script updates the `mcp-lambda-example-agentcore-gateways` IAM role trust policy to include both:

- `bedrock.amazonaws.com`
- `bedrock-agentcore.amazonaws.com`

This resolves common gateway authentication errors where the AgentCore service cannot assume the required IAM role.

## Athena Workgroup Setup

The FAERS search tool requires an Athena workgroup for running queries. This is created by a separate script rather than a CDK custom resource to keep the infrastructure simple.

### Usage

#### Option 1: Using the shell script (recommended)

```bash
# After CDK deployment, run:
./scripts/setup-athena.sh us-east-1 your-stack-name

# Example:
./scripts/setup-athena.sh us-east-1 riv-target-id-dev-backend
```

#### Option 2: Using npm scripts

```bash
# Auto-detect from stack
npm run setup:athena -- --region us-east-1 --stack-name your-stack-name

# Manual bucket specification
npm run setup:athena -- --region us-east-1 --query-results-bucket your-bucket-name

# Delete workgroup (cleanup)
npm run setup:athena:delete -- --region us-east-1
```

#### Option 3: Direct Python script

```bash
# Auto-detect from stack outputs
python3 scripts/setup-athena-workgroup.py --region us-east-1 --stack-name your-stack-name

# Manual specification
python3 scripts/setup-athena-workgroup.py --region us-east-1 --query-results-bucket your-bucket-name

# Delete workgroup
python3 scripts/setup-athena-workgroup.py --region us-east-1 --delete
```

### What it creates

The script creates an Athena workgroup named `faers-queries` with:

- Query results stored in the FAERS query results S3 bucket
- SSE-S3 encryption for query results
- CloudWatch metrics enabled
- Workgroup configuration enforcement enabled

### Deployment Order

1. **Deploy CDK stack first**: `npm run cdk deploy`
2. **Run Athena setup**: `./scripts/setup-athena.sh us-east-1 your-stack-name`
3. **FAERS Lambda function is ready to use**

### Cleanup

To remove the Athena workgroup:

```bash
python3 scripts/setup-athena-workgroup.py --region us-east-1 --delete
```

## Why not CDK Custom Resources?

We chose to use deployment scripts instead of CDK custom resources because:

- **Simplicity**: No additional Lambda functions or IAM roles in the CDK stack
- **Maintainability**: Easier to debug and modify standalone scripts
- **Flexibility**: Can be run independently of CDK deployments
- **Clarity**: Clear separation between infrastructure (CDK) and configuration (scripts)
