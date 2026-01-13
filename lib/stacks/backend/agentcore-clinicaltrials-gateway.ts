import { CustomResource, Duration } from "aws-cdk-lib";
import { PolicyStatement, Role, ServicePrincipal } from "aws-cdk-lib/aws-iam";
import { Function as LambdaFunction, Runtime, Code } from "aws-cdk-lib/aws-lambda";
import { Provider } from "aws-cdk-lib/custom-resources";
import { Construct } from "constructs";
import * as path from "path";

interface AgentcoreClinicalTrialsGatewayProps {
    clinicalTrialsLambdaArn: string;
}

export class AgentcoreClinicalTrialsGateway extends Construct {
    public readonly gatewayId: string;
    public readonly gatewayUrl: string;

    constructor(scope: Construct, id: string, props: AgentcoreClinicalTrialsGatewayProps) {
        super(scope, id);

        const { clinicalTrialsLambdaArn } = props;

        // Create IAM role for the gateway custom resource Lambda
        const gatewayCustomResourceRole = new Role(this, "GatewayCustomResourceRole", {
            assumedBy: new ServicePrincipal("lambda.amazonaws.com"),
            managedPolicies: [
                {
                    managedPolicyArn:
                        "arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole",
                },
            ],
        });

        // Add inline policy to the custom resource role
        gatewayCustomResourceRole.addToPolicy(
            new PolicyStatement({
                actions: [
                    "bedrock-agentcore-control:*",
                    "ssm:GetParameter",
                    "ssm:PutParameter",
                    "ssm:DeleteParameter",
                    "lambda:InvokeFunction",
                    "lambda:GetFunction",
                    "lambda:AddPermission",
                    "lambda:RemovePermission",
                ],
                resources: ["*"],
            })
        );

        // Create IAM role for the AgentCore Gateway
        const gatewayExecutionRole = new Role(this, "GatewayExecutionRole", {
            assumedBy: new ServicePrincipal("bedrock-agentcore.amazonaws.com"),
        });

        // Add inline policy to the gateway execution role
        gatewayExecutionRole.addToPolicy(
            new PolicyStatement({
                actions: ["lambda:InvokeFunction"],
                resources: [clinicalTrialsLambdaArn],
            })
        );

        // Create the custom resource Lambda function for gateway management
        const gatewayCustomResourceFunction = new LambdaFunction(
            this,
            "GatewayCustomResourceFunction",
            {
                runtime: Runtime.PYTHON_3_9,
                handler: "lambda_handler.handler",
                code: Code.fromAsset(
                    path.join(__dirname, "agentcore-tools/clinicaltrials-search/gateway-setup")
                ),
                timeout: Duration.minutes(10),
                role: gatewayCustomResourceRole,
                environment: {
                    LOG_LEVEL: "INFO",
                },
            }
        );

        // Create the custom resource provider
        const gatewayProvider = new Provider(this, "GatewayProvider", {
            onEventHandler: gatewayCustomResourceFunction,
        });

        // Create the custom resource for gateway management
        const gatewayResource = new CustomResource(this, "ClinicalTrialsGateway", {
            serviceToken: gatewayProvider.serviceToken,
            properties: {
                GatewayName: "clinicaltrials-gateway",
                LambdaArn: clinicalTrialsLambdaArn,
                RoleArn: gatewayExecutionRole.roleArn,
                Region: this.node.tryGetContext("region") || "us-east-1",
            },
        });

        // Extract outputs from the custom resource
        this.gatewayId = gatewayResource.getAttString("GatewayId");
        this.gatewayUrl = gatewayResource.getAttString("GatewayUrl");
    }
}
