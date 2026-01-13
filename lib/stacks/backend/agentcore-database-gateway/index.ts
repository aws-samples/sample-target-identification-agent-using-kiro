import * as path from "path";
import * as cdk from "aws-cdk-lib";
import { Duration, Fn, Stack } from "aws-cdk-lib";
import * as agentcore from "@aws-cdk/aws-bedrock-agentcore-alpha";
import * as cognito from "aws-cdk-lib/aws-cognito";
import * as ec2 from "aws-cdk-lib/aws-ec2";
import * as iam from "aws-cdk-lib/aws-iam";
import * as lambda from "aws-cdk-lib/aws-lambda";
import * as ssm from "aws-cdk-lib/aws-ssm";
import { NagSuppressions } from "cdk-nag";
import { Construct } from "constructs";

export interface AgentcoreDatabaseGatewayProps {
    /**
     * Optional name for the gateway
     * @default "DatabaseGateway"
     */
    gatewayName?: string;

    /**
     * Optional description for the gateway
     * @default "AgentCore Gateway for comprehensive biomedical database access"
     */
    description?: string;

    /**
     * Optional VPC for Lambda network configuration
     */
    vpc?: ec2.IVpc;

    /**
     * Optional security group for Lambda network configuration
     */
    securityGroup?: ec2.ISecurityGroup;
}

export class AgentcoreDatabaseGateway extends Construct {
    /**
     * The Gateway L2 construct
     */
    public readonly gateway: agentcore.Gateway;

    /**
     * The gateway ID
     */
    public readonly gatewayId: string;

    /**
     * The gateway URL for MCP tool access
     */
    public readonly gatewayUrl: string;

    /**
     * The Lambda function providing tool implementations
     */
    public readonly lambdaFunction: lambda.Function;

    /**
     * The Lambda function ARN
     */
    public readonly lambdaArn: string;

    /**
     * The Cognito User Pool for authentication
     */
    public readonly userPool: cognito.UserPool;

    /**
     * The Cognito M2M App Client with client secret
     */
    public readonly userPoolClient: cognito.UserPoolClient;

    /**
     * The OAuth domain prefix for token endpoint
     */
    public readonly oauthDomain: string;

    /**
     * The resource server ID for OAuth scopes
     */
    public readonly resourceServerId: string;

    /**
     * The SSM parameter storing gateway configuration
     */
    public readonly configParameter: ssm.StringParameter;

    constructor(scope: Construct, id: string, props?: AgentcoreDatabaseGatewayProps) {
        super(scope, id);

        const gatewayName = props?.gatewayName ?? "DatabaseGateway";
        const description =
            props?.description ?? "AgentCore Gateway for comprehensive biomedical database access";
        const region = Stack.of(this).region;
        const accountId = Stack.of(this).account;

        // Create SSM Parameter for USPTO API key using Custom Resource
        // CloudFormation doesn't support SecureString parameters directly, so we use AWS SDK
        const usptoApiKey = process.env.USPTO_API_KEY;
        if (!usptoApiKey) {
            throw new Error(
                "USPTO_API_KEY environment variable is required. " +
                "Ensure .env file exists with USPTO_API_KEY set."
            );
        }

        // Use AwsCustomResource to create SecureString parameter via SDK
        const usptoParamName = "/gateways/database-gateway/api-keys/uspto";
        new cdk.custom_resources.AwsCustomResource(this, "UsptoApiKeyParam", {
            onCreate: {
                service: "SSM",
                action: "putParameter",
                parameters: {
                    Name: usptoParamName,
                    Value: usptoApiKey,
                    Type: "SecureString",
                    Description: "USPTO API key for patent search",
                    Overwrite: false,
                },
                physicalResourceId: cdk.custom_resources.PhysicalResourceId.of(usptoParamName),
            },
            onUpdate: {
                service: "SSM",
                action: "putParameter",
                parameters: {
                    Name: usptoParamName,
                    Value: usptoApiKey,
                    Type: "SecureString",
                    Description: "USPTO API key for patent search",
                    Overwrite: true,
                },
                physicalResourceId: cdk.custom_resources.PhysicalResourceId.of(usptoParamName),
            },
            onDelete: {
                service: "SSM",
                action: "deleteParameter",
                parameters: {
                    Name: usptoParamName,
                },
            },
            policy: cdk.custom_resources.AwsCustomResourcePolicy.fromSdkCalls({
                resources: [`arn:aws:ssm:${region}:${accountId}:parameter${usptoParamName}`],
            }),
        });

        // Create Lambda function for database tools
        this.lambdaFunction = new lambda.Function(this, "DatabaseGatewayLambda", {
            functionName: "mcp-server-database-gateway",
            runtime: lambda.Runtime.PYTHON_3_11,
            handler: "lambda_function.lambda_handler",
            code: lambda.Code.fromAsset(
                path.join(__dirname, "../../../../gateways/database/function"),
                {
                    bundling: {
                        image: lambda.Runtime.PYTHON_3_11.bundlingImage,
                        command: [
                            'bash', '-c',
                            'pip install -r requirements.txt -t /asset-output && cp -au . /asset-output'
                        ],
                    },
                }
            ),
            memorySize: 1024,
            timeout: Duration.minutes(5),
            description: "Database Gateway with comprehensive biomedical database access",
            environment: {
                LOG_LEVEL: "INFO",
                USPTO_API_BASE_URL: "https://api.uspto.gov/api/v1/patent/applications/search",
                // SSM Parameter path for secure API key retrieval
                USPTO_API_KEY_PARAM: "/gateways/database-gateway/api-keys/uspto",
                PUBMED_API_BASE_URL: "https://eutils.ncbi.nlm.nih.gov/entrez/eutils",
                REQUEST_TIMEOUT: "30",
                MAX_RETRIES: "3",
            },
            ...(props?.vpc && props?.securityGroup
                ? {
                      vpc: props.vpc,
                      securityGroups: [props.securityGroup],
                      vpcSubnets: { subnetType: ec2.SubnetType.PRIVATE_WITH_EGRESS },
                  }
                : {}),
        });

        // Grant Bedrock model invocation permissions for LLM-powered query generation
        this.lambdaFunction.addToRolePolicy(
            new iam.PolicyStatement({
                effect: iam.Effect.ALLOW,
                actions: ["bedrock:InvokeModel", "bedrock:InvokeModelWithResponseStream"],
                resources: ["*"],
            })
        );

        // Grant SSM Parameter Store read permissions for secure API key retrieval
        this.lambdaFunction.addToRolePolicy(
            new iam.PolicyStatement({
                effect: iam.Effect.ALLOW,
                actions: ["ssm:GetParameter", "ssm:GetParameters"],
                resources: [
                    `arn:aws:ssm:${region}:${accountId}:parameter/gateways/database-gateway/api-keys/*`,
                ],
            })
        );

        // Grant KMS decrypt permissions for SSM SecureString parameters
        this.lambdaFunction.addToRolePolicy(
            new iam.PolicyStatement({
                effect: iam.Effect.ALLOW,
                actions: ["kms:Decrypt"],
                resources: ["*"], // SSM uses account default KMS key
            })
        );

        this.lambdaArn = this.lambdaFunction.functionArn;

        // ============================================================
        // Create Cognito resources for M2M authentication
        // (Following the same pattern as gateways/database/gateway_setup)
        // ============================================================

        // Create User Pool for M2M authentication
        this.userPool = new cognito.UserPool(this, "GatewayUserPool", {
            userPoolName: "database-agentcore-gateway-pool",
            selfSignUpEnabled: false,
            signInAliases: { email: true },
            removalPolicy: cdk.RemovalPolicy.DESTROY,
        });

        // Create User Pool Domain for OAuth2 token endpoint
        // This is required for client_credentials flow
        this.oauthDomain = `database-gateway-${accountId}`.toLowerCase();
        new cognito.UserPoolDomain(this, "GatewayUserPoolDomain", {
            userPool: this.userPool,
            cognitoDomain: {
                domainPrefix: this.oauthDomain,
            },
        });

        // Create Resource Server for M2M OAuth scopes
        this.resourceServerId = "database-agentcore-gateway-id";
        const resourceServer = new cognito.UserPoolResourceServer(this, "GatewayResourceServer", {
            userPool: this.userPool,
            identifier: this.resourceServerId,
            userPoolResourceServerName: "database-agentcore-gateway-name",
            scopes: [
                new cognito.ResourceServerScope({
                    scopeName: "gateway:read",
                    scopeDescription: "Read access to gateway tools",
                }),
                new cognito.ResourceServerScope({
                    scopeName: "gateway:write",
                    scopeDescription: "Write access to gateway tools",
                }),
            ],
        });

        // Create M2M User Pool Client with client secret
        this.userPoolClient = new cognito.UserPoolClient(this, "GatewayM2MClient", {
            userPool: this.userPool,
            userPoolClientName: "database-agentcore-gateway-client",
            generateSecret: true, // Required for M2M client credentials flow
            authFlows: {
                custom: true,
            },
            oAuth: {
                flows: {
                    clientCredentials: true,
                },
                scopes: [
                    cognito.OAuthScope.resourceServer(resourceServer, new cognito.ResourceServerScope({
                        scopeName: "gateway:read",
                        scopeDescription: "Read access",
                    })),
                    cognito.OAuthScope.resourceServer(resourceServer, new cognito.ResourceServerScope({
                        scopeName: "gateway:write",
                        scopeDescription: "Write access",
                    })),
                ],
            },
        });

        // Ensure resource server is created before the client
        this.userPoolClient.node.addDependency(resourceServer);

        // ============================================================
        // Create Gateway with custom JWT authorizer
        // ============================================================

        // Create Gateway with Cognito authorizer pointing to our M2M client
        this.gateway = new agentcore.Gateway(this, "Gateway", {
            gatewayName: gatewayName,
            description: description,
            authorizerConfiguration: agentcore.GatewayAuthorizer.usingCognito({
                userPool: this.userPool,
                allowedClients: [this.userPoolClient],
            }),
        });

        this.gatewayId = this.gateway.gatewayId;
        this.gatewayUrl = this.gateway.gatewayUrl ?? "";

        // Create Lambda target with tool schema
        agentcore.GatewayTarget.forLambda(this, "LambdaTarget", {
            gatewayTargetName: "DatabaseLambdaTarget",
            description: "Database Lambda Target with 30+ biomedical database tools",
            gateway: this.gateway,
            lambdaFunction: this.lambdaFunction,
            toolSchema: agentcore.ToolSchema.fromLocalAsset(
                path.join(__dirname, "tool-schema.json")
            ),
        });

        // Store gateway configuration in SSM Parameter Store
        const discoveryUrl = `https://cognito-idp.${region}.amazonaws.com/${this.userPool.userPoolId}/.well-known/openid-configuration`;

        this.configParameter = new ssm.StringParameter(this, "GatewayConfig", {
            parameterName: "/gateways/database-gateway",
            stringValue: Fn.sub(
                JSON.stringify({
                    gateway_id: "${GatewayId}",
                    gateway_url: "${GatewayUrl}",
                    gateway_name: gatewayName,
                    target_name: "DatabaseLambdaTarget",
                    lambda_arn: "${LambdaArn}",
                    user_pool_id: "${UserPoolId}",
                    client_id: "${ClientId}",
                    oauth_domain: "${OAuthDomain}",
                    resource_server_id: "${ResourceServerId}",
                    discovery_url: "${DiscoveryUrl}",
                    tools_count: 36,
                    description: "Database Gateway with comprehensive biomedical database access including USPTO patents and PubMed literature search",
                }),
                {
                    GatewayId: this.gatewayId,
                    GatewayUrl: this.gatewayUrl,
                    LambdaArn: this.lambdaArn,
                    UserPoolId: this.userPool.userPoolId,
                    ClientId: this.userPoolClient.userPoolClientId,
                    OAuthDomain: this.oauthDomain,
                    ResourceServerId: this.resourceServerId,
                    DiscoveryUrl: discoveryUrl,
                }
            ),
            description: "Database Gateway configuration for service discovery",
        });

        // Add CDK Nag suppressions
        NagSuppressions.addResourceSuppressions(
            this.lambdaFunction,
            [
                {
                    id: "AwsSolutions-IAM4",
                    reason: "Lambda function requires managed policies for VPC access",
                },
                {
                    id: "AwsSolutions-IAM5",
                    reason: "Bedrock model invocation requires wildcard resource for cross-region model access. KMS decrypt requires wildcard as SSM uses account default KMS key. SSM GetParameter is scoped to /gateways/database-gateway/api-keys/* path.",
                },
            ],
            true
        );

        NagSuppressions.addResourceSuppressions(
            this.userPool,
            [
                {
                    id: "AwsSolutions-COG1",
                    reason: "User Pool is for M2M authentication - password policy not applicable",
                },
                {
                    id: "AwsSolutions-COG2",
                    reason: "User Pool is for M2M client credentials flow - MFA not applicable",
                },
                {
                    id: "AwsSolutions-COG3",
                    reason: "AdvancedSecurityMode not required for M2M authentication",
                },
            ],
            true
        );
    }
}
