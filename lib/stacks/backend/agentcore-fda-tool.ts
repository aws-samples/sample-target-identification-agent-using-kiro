import { Duration, RemovalPolicy } from "aws-cdk-lib";
import { SecurityGroup, SubnetType, Vpc } from "aws-cdk-lib/aws-ec2";

import { LogGroup, RetentionDays } from "aws-cdk-lib/aws-logs";
import { NagSuppressions } from "cdk-nag";
import { Construct } from "constructs";
import * as path from "path";
import { CommonPythonFunction } from "../../common/constructs/lambda";

interface AgentcoreFDAToolProps {
    vpc?: Vpc;
    securityGroup?: SecurityGroup;
}

export class AgentcoreFDATool extends Construct {
    public readonly fdaLambdaFunction: CommonPythonFunction;
    public readonly fdaLambdaArn: string;
    public readonly toolSchemaPath: string;

    constructor(scope: Construct, id: string, props: AgentcoreFDAToolProps = {}) {
        super(scope, id);

        const { vpc, securityGroup } = props;

        // Create the FDA drug search Lambda function for Agentcore Gateway
        this.fdaLambdaFunction = new CommonPythonFunction(this, "fdaLambdaFunction", {
            entry: path.join(__dirname, "agentcore-tools/fda-drug-search"),
            description: "FDA Drug Search Tool for Amazon Bedrock Agentcore Gateway",
            functionName: "agentcore-fda-drug-search-tool",
            environment: {
                LOG_LEVEL: "INFO",
                FDA_API_BASE_URL: "https://api.fda.gov/drug/drugsfda.json",
            },
            memorySize: 1024,
            timeout: Duration.minutes(5), // FDA API can be slow
            ...(vpc && {
                vpc,
                vpcSubnets: {
                    subnetType: SubnetType.PRIVATE_WITH_EGRESS,
                },
                securityGroups: [securityGroup!],
            }),
        });

        // Create CloudWatch Log Group with proper retention
        new LogGroup(this, "fdaLambdaLogGroup", {
            logGroupName: `/aws/lambda/${this.fdaLambdaFunction.functionName}`,
            retention: RetentionDays.THREE_MONTHS,
            removalPolicy: RemovalPolicy.DESTROY,
        });

        // Store the Lambda ARN for Agentcore Gateway configuration
        this.fdaLambdaArn = this.fdaLambdaFunction.functionArn;

        // Store the tool schema path for reference
        this.toolSchemaPath = path.join(
            __dirname,
            "agentcore-tools/fda-drug-search/tool-schema.json"
        );

        // Add CDK Nag suppressions
        NagSuppressions.addResourceSuppressions(
            this.fdaLambdaFunction,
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
        const schemaPath = path.join(__dirname, "agentcore-tools/fda-drug-search/tool-schema.json");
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
            name: "FDADrugSearchTool",
            description: "FDA Drug Search Tool for pharmaceutical research and drug discovery",
            targetType: "lambda",
            lambdaArn: this.fdaLambdaArn,
            toolSchema: this.getToolSchema(),
        };
    }
}
