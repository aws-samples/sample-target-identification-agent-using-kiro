import { Duration, RemovalPolicy } from "aws-cdk-lib";
import { SecurityGroup, SubnetType, Vpc } from "aws-cdk-lib/aws-ec2";
import { Role, ServicePrincipal, PolicyStatement, Effect } from "aws-cdk-lib/aws-iam";
import { Function as LambdaFunction } from "aws-cdk-lib/aws-lambda";
import { LogGroup, RetentionDays } from "aws-cdk-lib/aws-logs";
import { StringParameter } from "aws-cdk-lib/aws-ssm";
import { CustomResource, Provider } from "aws-cdk-lib/custom-resources";
import { NagSuppressions } from "cdk-nag";
import { Construct } from "constructs";
import * as path from "path";
import { CommonPythonFunction } from "../../common/constructs/lambda";

interface AgentcoreAlphaFoldGatewayProps {
    vpc?: Vpc;
    securityGroup?: SecurityGroup;
    alphaFoldLambdaArn: string;
    region?: string;
}

export class AgentcoreAlphaFoldGateway extends Construct {
    public readonly gatewaySetupFunction: CommonPythonFunction;
    public readonly gatewayRole: Role;
    public readonly gatewayId: string;
    public readonly gatewayUrl: string;

    constructor(scope: Construct, id: string, props: AgentcoreAlphaFoldGatewayProps) {
        super(scope, id);

        const { vpc, securityGroup, alphaFoldLambdaArn, region = "us-east-1" } = props;

        // Create IAM role for AgentCore Gateway
        this.gatewayRole = new Role(this, "AgentCoreGatewayRole", {
            roleName: "alphafold-mcp-agentcore-gateway-role",
            assumedBy: new ServicePrincipal("bedrock.amazonaws.com"),
            description: "Role for AlphaFold MCP AgentCore Gateway",
        });

        // Add permissions for the gateway to invoke Lambda functions
        this.gatewayRole.addToPolicy(
            new PolicyStatement({
                effect: Effect.ALLOW,
                actions: ["lambda:InvokeFunction", "lambda:GetFunction"],
                resources: [alphaFoldLambdaArn],
            })
        );

        // Add permissions for AgentCore Gateway operations
        this.gatewayRole.addToPolicy(
            new PolicyStatement({
                effect: Effect.ALLOW,
                actions: [
                    "bedrock-agentcore:*",
                    "logs:CreateLogGroup",
                    "logs:CreateLogStream",
                    "logs:PutLogEvents",
                ],
                resources: ["*"],
            })
        );

        // Create Lambda function for gateway setup
        this.gatewaySetupFunction = new CommonPythonFunction(this, "GatewaySetupFunction", {
            entry: path.join(__dirname, "agentcore-tools/alphafold/gateway-setup"),
            description: "Setup function for AlphaFold AgentCore Gateway",
            functionName: "alphafold-agentcore-gateway-setup",
            environment: {
                LOG_LEVEL: "INFO",
                ALPHAFOLD_LAMBDA_ARN: alphaFoldLambdaArn,
                GATEWAY_ROLE_ARN: this.gatewayRole.roleArn,
                REGION: region,
            },
            memorySize: 512,
            timeout: Duration.minutes(10),
            ...(vpc && {
                vpc,
                vpcSubnets: {
                    subnetType: SubnetType.PRIVATE_WITH_EGRESS,
                },
                securityGroups: [securityGroup!],
            }),
        });

        // Grant permissions to the setup function
        this.gatewaySetupFunction.addToRolePolicy(
            new PolicyStatement({
                effect: Effect.ALLOW,
                actions: [
                    "bedrock-agentcore-control:*",
                    "ssm:PutParameter",
                    "ssm:GetParameter",
                    "ssm:DeleteParameter",
                    "sts:GetCallerIdentity",
                ],
                resources: ["*"],
            })
        );

        // Create CloudWatch Log Group
        new LogGroup(this, "GatewaySetupLogGroup", {
            logGroupName: `/aws/lambda/${this.gatewaySetupFunction.functionName}`,
            retention: RetentionDays.THREE_MONTHS,
            removalPolicy: RemovalPolicy.DESTROY,
        });

        // Create Custom Resource Provider
        const provider = new Provider(this, "GatewayProvider", {
            onEventHandler: this.gatewaySetupFunction,
            logRetention: RetentionDays.THREE_MONTHS,
        });

        // Create Custom Resource to manage the gateway
        const gatewayResource = new CustomResource(this, "AlphaFoldGateway", {
            serviceToken: provider.serviceToken,
            properties: {
                GatewayName: "AlphaFold-MCP-Gateway",
                LambdaArn: alphaFoldLambdaArn,
                RoleArn: this.gatewayRole.roleArn,
                Region: region,
            },
        });

        // Store gateway information in SSM for reference
        const gatewayInfoParam = new StringParameter(this, "GatewayInfoParameter", {
            parameterName: "/alphafold/agentcore-gateway/info",
            stringValue: gatewayResource.getAttString("GatewayInfo"),
            description: "AlphaFold AgentCore Gateway information",
        });

        // Extract gateway ID and URL from the custom resource
        this.gatewayId = gatewayResource.getAttString("GatewayId");
        this.gatewayUrl = gatewayResource.getAttString("GatewayUrl");

        // Add CDK Nag suppressions
        NagSuppressions.addResourceSuppressions(
            this.gatewaySetupFunction,
            [
                {
                    id: "AwsSolutions-IAM4",
                    reason: "Lambda function requires managed policies for VPC and CloudWatch access.",
                },
                {
                    id: "AwsSolutions-IAM5",
                    reason: "Wildcard permissions needed for AgentCore Gateway operations.",
                },
            ],
            true
        );

        NagSuppressions.addResourceSuppressions(
            this.gatewayRole,
            [
                {
                    id: "AwsSolutions-IAM5",
                    reason: "Wildcard permissions needed for AgentCore Gateway operations.",
                },
            ],
            true
        );
    }

    /**
     * Get the gateway configuration for external reference
     */
    public getGatewayConfig(): {
        gatewayId: string;
        gatewayUrl: string;
        roleArn: string;
        lambdaArn: string;
    } {
        return {
            gatewayId: this.gatewayId,
            gatewayUrl: this.gatewayUrl,
            roleArn: this.gatewayRole.roleArn,
            lambdaArn: this.gatewaySetupFunction.environment.ALPHAFOLD_LAMBDA_ARN!,
        };
    }
}
