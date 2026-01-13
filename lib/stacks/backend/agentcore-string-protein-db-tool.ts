import { Duration, RemovalPolicy } from "aws-cdk-lib";
import { SecurityGroup, SubnetType, Vpc } from "aws-cdk-lib/aws-ec2";

import { LogGroup, RetentionDays } from "aws-cdk-lib/aws-logs";
import { NagSuppressions } from "cdk-nag";
import { Construct } from "constructs";
import * as path from "path";
import { CommonPythonFunction } from "../../common/constructs/lambda";

interface AgentcoreStringProteinDBToolProps {
    vpc?: Vpc;
    securityGroup?: SecurityGroup;
}

export class AgentcoreStringProteinDBTool extends Construct {
    public readonly stringProteinDBLambdaFunction: CommonPythonFunction;
    public readonly stringProteinDBLambdaArn: string;
    public readonly toolSchemaPath: string;

    constructor(scope: Construct, id: string, props: AgentcoreStringProteinDBToolProps = {}) {
        super(scope, id);

        const { vpc, securityGroup } = props;

        // Create the STRING Protein Database Lambda function for Agentcore Gateway
        this.stringProteinDBLambdaFunction = new CommonPythonFunction(
            this,
            "stringProteinDBLambdaFunction",
            {
                entry: path.join(__dirname, "agentcore-tools/string-protein-db"),
                description: "STRING Protein Database Tool for Amazon Bedrock Agentcore Gateway",
                functionName: "agentcore-string-protein-db-tool",
                environment: {
                    LOG_LEVEL: "INFO",
                    STRING_API_BASE_URL: "https://string-db.org/api",
                    REQUEST_TIMEOUT: "30",
                    MAX_RETRIES: "3",
                    ENABLE_PERFORMANCE_METRICS: "true",
                    LOG_SLOW_REQUESTS: "true",
                    SLOW_REQUEST_THRESHOLD_MS: "5000",
                    LOG_LARGE_RESPONSES: "true",
                    LARGE_RESPONSE_THRESHOLD_BYTES: "1048576", // 1MB
                    RETRY_BASE_DELAY: "1.0",
                    RETRY_MAX_DELAY: "60.0",
                    RETRY_EXPONENTIAL_BASE: "2.0",
                    RETRY_JITTER: "true",
                    CB_FAILURE_THRESHOLD: "5",
                    CB_RECOVERY_TIMEOUT: "60",
                },
                memorySize: 1024,
                timeout: Duration.minutes(5), // STRING API can be slow for complex queries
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
        new LogGroup(this, "stringProteinDBLambdaLogGroup", {
            logGroupName: `/aws/lambda/${this.stringProteinDBLambdaFunction.functionName}`,
            retention: RetentionDays.THREE_MONTHS,
            removalPolicy: RemovalPolicy.DESTROY,
        });

        // Store the Lambda ARN for Agentcore Gateway configuration
        this.stringProteinDBLambdaArn = this.stringProteinDBLambdaFunction.functionArn;

        // Store the tool schema path for reference
        this.toolSchemaPath = path.join(
            __dirname,
            "agentcore-tools/string-protein-db/tool-schema.json"
        );

        // Add CDK Nag suppressions
        NagSuppressions.addResourceSuppressions(
            this.stringProteinDBLambdaFunction,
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
    public getToolSchema(): Record<string, unknown>[] {
        // eslint-disable-next-line @typescript-eslint/no-require-imports
        const fs = require("fs");
        const schemaPath = path.join(
            __dirname,
            "agentcore-tools/string-protein-db/tool-schema.json"
        );
        return JSON.parse(fs.readFileSync(schemaPath, "utf8")) as Record<string, unknown>[];
    }

    /**
     * Get the configuration object for creating an Agentcore Gateway target
     */
    public getAgentcoreTargetConfig(): {
        name: string;
        description: string;
        targetType: string;
        lambdaArn: string;
        toolSchema: Record<string, unknown>[];
    } {
        return {
            name: "StringProteinDBTool",
            description:
                "STRING Protein Database Tool for protein interaction analysis, pathway mapping, and molecular network research",
            targetType: "lambda",
            lambdaArn: this.stringProteinDBLambdaArn,
            toolSchema: this.getToolSchema(),
        };
    }
}
