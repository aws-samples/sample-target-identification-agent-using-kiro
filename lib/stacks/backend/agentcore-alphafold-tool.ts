import { Duration, RemovalPolicy } from "aws-cdk-lib";
import { SecurityGroup, SubnetType, Vpc } from "aws-cdk-lib/aws-ec2";

import { LogGroup, RetentionDays } from "aws-cdk-lib/aws-logs";
import { NagSuppressions } from "cdk-nag";
import { Construct } from "constructs";
import * as path from "path";
import { CommonPythonFunction } from "../../common/constructs/lambda";

interface AgentcoreAlphaFoldToolProps {
    vpc?: Vpc;
    securityGroup?: SecurityGroup;
}

export class AgentcoreAlphaFoldTool extends Construct {
    public readonly alphaFoldLambdaFunction: CommonPythonFunction;
    public readonly alphaFoldLambdaArn: string;
    public readonly toolSchemaPath: string;

    constructor(scope: Construct, id: string, props: AgentcoreAlphaFoldToolProps = {}) {
        super(scope, id);

        const { vpc, securityGroup } = props;

        // Create the AlphaFold MCP server Lambda function for Agentcore Gateway
        this.alphaFoldLambdaFunction = new CommonPythonFunction(this, "alphaFoldLambdaFunction", {
            entry: path.join(__dirname, "agentcore-tools/alphafold"),
            description: "AlphaFold MCP Server for Amazon Bedrock Agentcore Gateway",
            functionName: "agentcore-alphafold-mcp-server",
            environment: {
                LOG_LEVEL: "INFO",
                ALPHAFOLD_API_BASE_URL: "https://alphafold.ebi.ac.uk/api",
            },
            memorySize: 1024,
            timeout: Duration.minutes(5), // AlphaFold API can be slow for batch operations
            ...(vpc && {
                vpc,
                vpcSubnets: {
                    subnetType: SubnetType.PRIVATE_WITH_EGRESS,
                },
                securityGroups: [securityGroup!],
            }),
        });

        // Create CloudWatch Log Group with proper retention
        new LogGroup(this, "alphaFoldLambdaLogGroup", {
            logGroupName: `/aws/lambda/${this.alphaFoldLambdaFunction.functionName}`,
            retention: RetentionDays.THREE_MONTHS,
            removalPolicy: RemovalPolicy.DESTROY,
        });

        // Store the Lambda ARN for Agentcore Gateway configuration
        this.alphaFoldLambdaArn = this.alphaFoldLambdaFunction.functionArn;

        // Store the tool schema path for reference
        this.toolSchemaPath = path.join(__dirname, "agentcore-tools/alphafold/tool-schema.json");

        // Add CDK Nag suppressions
        NagSuppressions.addResourceSuppressions(
            this.alphaFoldLambdaFunction,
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
        const schemaPath = path.join(__dirname, "agentcore-tools/alphafold/tool-schema.json");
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
            name: "AlphaFoldMCPServer",
            description: "AlphaFold MCP Server for protein structure analysis and drug discovery",
            targetType: "lambda",
            lambdaArn: this.alphaFoldLambdaArn,
            toolSchema: this.getToolSchema(),
        };
    }
}
