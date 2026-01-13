/**
 * AgentCore Unified Research Agent Construct
 *
 * CDK construct that deploys the unified-research-agent to AgentCore Runtime
 * using L2 constructs from @aws-cdk/aws-bedrock-agentcore-alpha.
 */

import { RemovalPolicy, Stack } from "aws-cdk-lib";
import * as cognito from "aws-cdk-lib/aws-cognito";
import { ISecurityGroup, IVpc, SubnetType } from "aws-cdk-lib/aws-ec2";
import { Platform } from "aws-cdk-lib/aws-ecr-assets";
import { Effect, PolicyStatement } from "aws-cdk-lib/aws-iam";
import * as secretsmanager from "aws-cdk-lib/aws-secretsmanager";
import { StringParameter } from "aws-cdk-lib/aws-ssm";
import * as agentcore from "@aws-cdk/aws-bedrock-agentcore-alpha";
import { NagSuppressions } from "cdk-nag";
import { Construct } from "constructs";
import { join } from "path";
import { AgentcoreDatabaseGateway } from "../agentcore-database-gateway";

export interface AgentcoreUnifiedResearchAgentProps {
    /**
     * Optional VPC for private network configuration
     */
    vpc?: IVpc;

    /**
     * Optional security group for network configuration
     */
    securityGroup?: ISecurityGroup;

    /**
     * Optional environment variable overrides
     */
    environmentVariables?: Record<string, string>;

    /**
     * Optional AgentCore Memory ID for conversation persistence
     */
    memoryId?: string;

    /**
     * Optional description for the agent runtime
     */
    description?: string;

    /**
     * Optional gateway to integrate with the agent runtime.
     * When provided, the runtime will be configured with gateway
     * connection details (ID, URL, Cognito credentials) and necessary
     * IAM permissions for gateway invocation and authentication.
     * 
     * The integration enables the agent to:
     * - Discover and connect to the gateway at runtime
     * - Authenticate using Cognito M2M client credentials flow
     * - Access all biomedical database tools provided by the gateway
     */
    gateway?: AgentcoreDatabaseGateway;
}

/**
 * Default environment variables for the unified research agent
 */
const DEFAULT_ENVIRONMENT_VARIABLES: Record<string, string> = {
    AWS_REGION: "us-east-1",
    AWS_DEFAULT_REGION: "us-east-1",
    BEDROCK_MODEL_ID: "us.anthropic.claude-haiku-4-5-20251001-v1:0",
    OBSERVABILITY_LEVEL: "STANDARD",
    PYTHONUNBUFFERED: "1",
    LOG_LEVEL: "INFO",
};

/**
 * Construct for deploying the Unified Research Agent to AgentCore Runtime
 *
 * Creates:
 * - AgentCore Runtime with Docker image built from agent source
 * - IAM execution role with Bedrock and Memory permissions
 * - SSM Parameter for runtime ARN discovery
 */
export class AgentcoreUnifiedResearchAgent extends Construct {
    /**
     * The AgentCore Runtime L2 construct
     */
    public readonly runtime: agentcore.Runtime;

    /**
     * The ARN of the AgentCore Runtime
     */
    public readonly runtimeArn: string;

    /**
     * The SSM parameter storing the runtime ARN
     */
    public readonly arnParameter: StringParameter;

    /**
     * The agent name
     */
    public readonly agentName: string = "unified_research_agent";

    /**
     * The Cognito app client for gateway M2M authentication (if gateway is integrated)
     */
    public readonly gatewayAppClient?: cognito.UserPoolClient;

    /**
     * The Secrets Manager secret storing the gateway client secret (if gateway is integrated)
     */
    public readonly gatewayClientSecret?: secretsmanager.Secret;

    /**
     * Whether gateway integration is enabled
     */
    public readonly gatewayIntegrated: boolean;

    constructor(scope: Construct, id: string, props: AgentcoreUnifiedResearchAgentProps = {}) {
        super(scope, id);

        const { vpc, securityGroup, environmentVariables, memoryId, description, gateway } = props;

        // Track gateway integration status
        this.gatewayIntegrated = !!gateway;

        // Merge default environment variables with overrides
        const mergedEnvVars: Record<string, string> = {
            ...DEFAULT_ENVIRONMENT_VARIABLES,
            ...environmentVariables,
        };

        // Add memory ID to environment if provided
        if (memoryId) {
            mergedEnvVars.AGENTCORE_MEMORY_ID = memoryId;
        }

        // Add gateway configuration to environment if gateway is provided
        // The gateway construct now creates all Cognito resources (User Pool, Domain, Resource Server, M2M Client)
        if (gateway) {
            const region = Stack.of(this).region;
            
            // Add gateway connection environment variables
            mergedEnvVars.AGENTCORE_GATEWAY_ID = gateway.gatewayId;
            mergedEnvVars.AGENTCORE_GATEWAY_URL = gateway.gatewayUrl;
            
            // Add Cognito authentication environment variables from gateway
            mergedEnvVars.AGENTCORE_GATEWAY_USER_POOL_ID = gateway.userPool.userPoolId;
            mergedEnvVars.AGENTCORE_GATEWAY_CLIENT_ID = gateway.userPoolClient.userPoolClientId;
            mergedEnvVars.AGENTCORE_GATEWAY_OAUTH_DOMAIN = gateway.oauthDomain;
            mergedEnvVars.AGENTCORE_GATEWAY_RESOURCE_SERVER_ID = gateway.resourceServerId;
            mergedEnvVars.AGENTCORE_GATEWAY_AUTH_URL = `https://cognito-idp.${region}.amazonaws.com/${gateway.userPool.userPoolId}`;
        }

        // Create the agent runtime artifact from the agents directory
        // Build context is agents/ to include both framework/ and unified-research-agent/
        // The Dockerfile is in unified-research-agent/ and references paths relative to agents/
        const agentRuntimeArtifact = agentcore.AgentRuntimeArtifact.fromAsset(
            join(__dirname, "../../../../agents"),
            {
                platform: Platform.LINUX_ARM64,
                file: "unified-research-agent/Dockerfile",
            }
        );

        // Configure network settings
        const networkConfiguration = vpc
            ? agentcore.RuntimeNetworkConfiguration.usingVpc(this, {
                  vpc,
                  vpcSubnets: { subnetType: SubnetType.PRIVATE_WITH_EGRESS },
                  securityGroups: securityGroup ? [securityGroup] : undefined,
              })
            : agentcore.RuntimeNetworkConfiguration.usingPublicNetwork();

        // Create the AgentCore Runtime using L2 construct
        this.runtime = new agentcore.Runtime(this, "Runtime", {
            runtimeName: this.agentName,
            agentRuntimeArtifact,
            networkConfiguration,
            protocolConfiguration: agentcore.ProtocolType.HTTP,
            environmentVariables: mergedEnvVars,
            description:
                description ||
                "Unified Research Agent with multi-domain pharmaceutical expertise",
            tags: {
                Application: "riv-target-id",
                Agent: this.agentName,
            },
        });

        // Store the runtime ARN
        this.runtimeArn = this.runtime.agentRuntimeArn;

        // Add Bedrock model invocation permissions to the execution role
        this.runtime.addToRolePolicy(
            new PolicyStatement({
                sid: "BedrockModelInvocation",
                effect: Effect.ALLOW,
                actions: ["bedrock:InvokeModel", "bedrock:InvokeModelWithResponseStream"],
                resources: [
                    "arn:aws:bedrock:*::foundation-model/*",
                    `arn:aws:bedrock:*:*:inference-profile/*`,
                ],
            })
        );

        // Add SSM Parameter Store read access for gateway configuration
        this.runtime.addToRolePolicy(
            new PolicyStatement({
                sid: "SSMParameterAccess",
                effect: Effect.ALLOW,
                actions: ["ssm:GetParameter", "ssm:GetParameters"],
                resources: ["arn:aws:ssm:*:*:parameter/agents/*", "arn:aws:ssm:*:*:parameter/*Gateway*"],
            })
        );

        // Add AgentCore Memory permissions if memory ID is provided
        if (memoryId) {
            this.runtime.addToRolePolicy(
                new PolicyStatement({
                    sid: "AgentCoreMemoryAccess",
                    effect: Effect.ALLOW,
                    actions: [
                        "bedrock-agentcore:GetMemory",
                        "bedrock-agentcore:CreateMemoryRecord",
                        "bedrock-agentcore:SearchMemory",
                        "bedrock-agentcore:DeleteMemoryRecord",
                        "bedrock-agentcore:ListEvents",
                        "bedrock-agentcore:GetEvent",
                        "bedrock-agentcore:CreateEvent",
                        "bedrock-agentcore:ListSessions",
                    ],
                    resources: [`arn:aws:bedrock-agentcore:*:*:memory/${memoryId}`],
                })
            );
        }

        // Add gateway integration permissions if gateway is provided
        if (gateway) {
            // Grant Lambda invoke permission on gateway function
            this.runtime.addToRolePolicy(
                new PolicyStatement({
                    sid: "GatewayLambdaInvoke",
                    effect: Effect.ALLOW,
                    actions: ["lambda:InvokeFunction"],
                    resources: [gateway.lambdaFunction.functionArn],
                })
            );

            // Grant SSM parameter read permission for gateway config
            this.runtime.addToRolePolicy(
                new PolicyStatement({
                    sid: "GatewaySSMParameterRead",
                    effect: Effect.ALLOW,
                    actions: ["ssm:GetParameter"],
                    resources: [gateway.configParameter.parameterArn],
                })
            );

            // Grant Cognito token retrieval permission if user pool exists
            if (gateway.userPool) {
                this.runtime.addToRolePolicy(
                    new PolicyStatement({
                        sid: "GatewayCognitoAuth",
                        effect: Effect.ALLOW,
                        actions: [
                            "cognito-idp:InitiateAuth",
                            "cognito-idp:DescribeUserPoolClient",
                        ],
                        resources: [gateway.userPool.userPoolArn],
                    })
                );
            }

            // Add CDK Nag suppressions for gateway integration
            NagSuppressions.addResourceSuppressions(
                this.runtime,
                [
                    {
                        id: "AwsSolutions-IAM5",
                        reason: "Gateway integration requires specific permissions for Lambda, SSM, and Cognito resources.",
                    },
                ],
                true
            );
        }

        // Create SSM Parameter to store the runtime ARN for service discovery
        this.arnParameter = new StringParameter(this, "RuntimeArnParameter", {
            parameterName: `/agents/${this.agentName}_arn`,
            stringValue: this.runtimeArn,
            description: `ARN for ${this.agentName} AgentCore Runtime`,
        });
        this.arnParameter.applyRemovalPolicy(RemovalPolicy.DESTROY);

        // Add CDK Nag suppressions
        NagSuppressions.addResourceSuppressions(
            this.runtime,
            [
                {
                    id: "AwsSolutions-IAM4",
                    reason: "AgentCore Runtime requires managed policies for ECR, CloudWatch, and X-Ray access.",
                },
                {
                    id: "AwsSolutions-IAM5",
                    reason: "Bedrock model invocation requires wildcard for foundation models and inference profiles.",
                },
            ],
            true
        );
    }

    /**
     * Grant invoke permissions to a grantee (e.g., Lambda function role)
     * Grants both InvokeAgentRuntime and InvokeAgentRuntimeForUser permissions
     */
    public grantInvoke(grantee: import("aws-cdk-lib/aws-iam").IGrantable) {
        return this.runtime.grantInvoke(grantee);
    }
}
