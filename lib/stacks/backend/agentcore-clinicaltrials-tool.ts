import { Duration, RemovalPolicy, Stack } from "aws-cdk-lib";
import { SecurityGroup, SubnetType, Vpc } from "aws-cdk-lib/aws-ec2";
import { PolicyStatement, ServicePrincipal, AccountPrincipal } from "aws-cdk-lib/aws-iam";
import { LogGroup, RetentionDays } from "aws-cdk-lib/aws-logs";
import { NagSuppressions } from "cdk-nag";
import { Construct } from "constructs";
import * as path from "path";
import { CommonPythonFunction } from "../../common/constructs/lambda";

interface AgentcoreClinicalTrialsToolProps {
    vpc?: Vpc;
    securityGroup?: SecurityGroup;
}

export class AgentcoreClinicalTrialsTool extends Construct {
    public readonly clinicalTrialsLambdaFunction: CommonPythonFunction;
    public readonly clinicalTrialsLambdaArn: string;
    public readonly toolSchemaPath: string;

    constructor(scope: Construct, id: string, props: AgentcoreClinicalTrialsToolProps = {}) {
        super(scope, id);

        const { vpc, securityGroup } = props;

        // Create the ClinicalTrials search Lambda function for Agentcore Gateway
        this.clinicalTrialsLambdaFunction = new CommonPythonFunction(
            this,
            "clinicalTrialsLambdaFunction",
            {
                entry: path.join(__dirname, "agentcore-tools/clinicaltrials-search"),
                description: "ClinicalTrials.gov Search Tool for Amazon Bedrock Agentcore Gateway",
                functionName: "agentcore-clinicaltrials-search-tool-test",
                handler: "handler",
                environment: {
                    LOG_LEVEL: "INFO",
                    CLINICALTRIALS_API_BASE_URL: "https://clinicaltrials.gov/api/v2/studies",
                    REQUEST_TIMEOUT: "30",
                    MAX_RETRIES: "3",
                },
                memorySize: 1024,
                timeout: Duration.minutes(5), // ClinicalTrials.gov API can be slow for complex queries
                ...(vpc && {
                    vpc,
                    vpcSubnets: {
                        subnetType: SubnetType.PRIVATE_WITH_EGRESS,
                    },
                    securityGroups: [securityGroup!],
                }),
            }
        );

        // Create CloudWatch Log Group with proper retention
        new LogGroup(this, "clinicalTrialsLambdaLogGroup", {
            logGroupName: `/aws/lambda/${this.clinicalTrialsLambdaFunction.functionName}`,
            retention: RetentionDays.THREE_MONTHS,
            removalPolicy: RemovalPolicy.DESTROY,
        });

        // Add resource-based policy to allow Bedrock service to invoke the Lambda function
        this.clinicalTrialsLambdaFunction.addPermission("BedrockServiceInvoke", {
            principal: new ServicePrincipal("bedrock.amazonaws.com"),
            action: "lambda:InvokeFunction",
            sourceAccount: Stack.of(this).account,
        });

        // Add resource-based policy to allow AgentCore Gateway role to invoke the Lambda function
        // Note: The specific role ARN will be created by the gateway construct
        this.clinicalTrialsLambdaFunction.addPermission("AgentCoreGatewayInvoke", {
            principal: new AccountPrincipal(Stack.of(this).account),
            action: "lambda:InvokeFunction",
            sourceAccount: Stack.of(this).account,
        });

        // Store the Lambda ARN for Agentcore Gateway configuration
        this.clinicalTrialsLambdaArn = this.clinicalTrialsLambdaFunction.functionArn;

        // Store the tool schema path for reference
        this.toolSchemaPath = path.join(
            __dirname,
            "agentcore-tools/clinicaltrials-search/tool-schema.json"
        );

        // Add CDK Nag suppressions
        NagSuppressions.addResourceSuppressions(
            this.clinicalTrialsLambdaFunction,
            [
                {
                    id: "AwsSolutions-IAM4",
                    reason: "Lambda function requires managed policies for VPC and CloudWatch access.",
                },
            ],
            true
        );
    }

    /**
     * Get the tool schema for Agentcore Gateway configuration
     */
    public getToolSchema(): Record<string, unknown> {
        // eslint-disable-next-line @typescript-eslint/no-require-imports
        const fs = require("fs");
        const schemaPath = path.join(
            __dirname,
            "agentcore-tools/clinicaltrials-search/tool-schema.json"
        );
        return JSON.parse(fs.readFileSync(schemaPath, "utf8")) as Record<string, unknown>;
    }

    /**
     * Get the configuration object for creating an Agentcore Gateway target
     */
    public getAgentcoreTargetConfig(): {
        name: string;
        description: string;
        targetType: string;
        lambdaArn: string;
        toolSchema: Record<string, unknown>;
    } {
        return {
            name: "ClinicalTrialsSearchTool",
            description: "ClinicalTrials.gov Search Tool for clinical trial discovery and analysis",
            targetType: "lambda",
            lambdaArn: this.clinicalTrialsLambdaArn,
            toolSchema: this.getToolSchema(),
        };
    }
}
