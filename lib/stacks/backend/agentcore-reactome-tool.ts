import { Duration, RemovalPolicy } from "aws-cdk-lib";
import { SecurityGroup, SubnetType, Vpc } from "aws-cdk-lib/aws-ec2";
import { LogGroup, RetentionDays } from "aws-cdk-lib/aws-logs";
import { NagSuppressions } from "cdk-nag";
import { Construct } from "constructs";
import * as path from "path";
import { CommonNodejsFunction } from "../../common/constructs/lambda";

interface AgentcoreReactomeToolProps {
    vpc?: Vpc;
    securityGroup?: SecurityGroup;
}

export class AgentcoreReactomeTool extends Construct {
    public readonly reactomeLambdaFunction: CommonNodejsFunction;
    public readonly reactomeLambdaArn: string;
    public readonly toolSchemaPath: string;

    constructor(scope: Construct, id: string, props: AgentcoreReactomeToolProps = {}) {
        super(scope, id);

        const { vpc, securityGroup } = props;

        // Create the Reactome pathway analysis Lambda function for Agentcore Gateway
        this.reactomeLambdaFunction = new CommonNodejsFunction(this, "reactomeLambdaFunction", {
            entry: path.join(__dirname, "agentcore-tools/reactome/index.ts"),
            description: "Reactome Pathway Analysis Tool for Amazon Bedrock Agentcore Gateway",
            functionName: "agentcore-reactome-pathway-tool",
            environment: {
                LOG_LEVEL: "INFO",
                REACTOME_API_BASE_URL: "https://reactome.org/ContentService",
            },
            memorySize: 1024,
            timeout: Duration.minutes(5), // Reactome API can be slow for complex queries
            ...(vpc && {
                vpc,
                vpcSubnets: {
                    subnetType: SubnetType.PRIVATE_WITH_EGRESS,
                },
                securityGroups: [securityGroup!],
            }),
        });

        // Create CloudWatch Log Group with proper retention
        new LogGroup(this, "reactomeLambdaLogGroup", {
            logGroupName: `/aws/lambda/${this.reactomeLambdaFunction.functionName}`,
            retention: RetentionDays.THREE_MONTHS,
            removalPolicy: RemovalPolicy.DESTROY,
        });

        // Store the Lambda ARN for Agentcore Gateway configuration
        this.reactomeLambdaArn = this.reactomeLambdaFunction.functionArn;

        // Store the tool schema path for reference
        this.toolSchemaPath = path.join(__dirname, "agentcore-tools/reactome/tool-schema.json");

        // Add CDK Nag suppressions
        NagSuppressions.addResourceSuppressions(
            this.reactomeLambdaFunction,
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
        const schemaPath = path.join(__dirname, "agentcore-tools/reactome/tool-schema.json");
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
            name: "ReactomePathwayTool",
            description:
                "Reactome Pathway Analysis Tool for systems biology and drug target identification",
            targetType: "lambda",
            lambdaArn: this.reactomeLambdaArn,
            toolSchema: this.getToolSchema(),
        };
    }
}
