import { Duration, RemovalPolicy } from "aws-cdk-lib";
import { SecurityGroup, SubnetType, Vpc } from "aws-cdk-lib/aws-ec2";

import { LogGroup, RetentionDays } from "aws-cdk-lib/aws-logs";
import { NagSuppressions } from "cdk-nag";
import { Construct } from "constructs";
import * as path from "path";
import { CommonPythonFunction } from "../../common/constructs/lambda";

interface AgentcorePubMedToolProps {
    vpc?: Vpc;
    securityGroup?: SecurityGroup;
}

export class AgentcorePubMedTool extends Construct {
    public readonly pubmedLambdaFunction: CommonPythonFunction;
    public readonly pubmedLambdaArn: string;
    public readonly toolSchemaPath: string;

    constructor(scope: Construct, id: string, props: AgentcorePubMedToolProps = {}) {
        super(scope, id);

        const { vpc, securityGroup } = props;

        // Create the PubMed literature search Lambda function for Agentcore Gateway
        this.pubmedLambdaFunction = new CommonPythonFunction(this, "pubmedLambdaFunction", {
            entry: path.join(__dirname, "agentcore-tools/pubmed-search"),
            description: "PubMed Literature Search Tool for Amazon Bedrock Agentcore Gateway",
            functionName: "agentcore-pubmed-search-tool-test",
            handler: "handler",
            environment: {
                LOG_LEVEL: "INFO",
                PUBMED_API_BASE_URL: "https://eutils.ncbi.nlm.nih.gov/entrez/eutils",
                REQUEST_TIMEOUT: "30",
                MAX_RETRIES: "3",
            },
            memorySize: 1024,
            timeout: Duration.minutes(5), // PubMed API can be slow for complex queries
            ...(vpc && {
                vpc,
                vpcSubnets: {
                    subnetType: SubnetType.PRIVATE_WITH_EGRESS,
                },
                securityGroups: [securityGroup!],
            }),
        });

        // Create CloudWatch Log Group with proper retention
        new LogGroup(this, "pubmedLambdaLogGroup", {
            logGroupName: `/aws/lambda/${this.pubmedLambdaFunction.functionName}`,
            retention: RetentionDays.THREE_MONTHS,
            removalPolicy: RemovalPolicy.DESTROY,
        });

        // Store the Lambda ARN for Agentcore Gateway configuration
        this.pubmedLambdaArn = this.pubmedLambdaFunction.functionArn;

        // Store the tool schema path for reference
        this.toolSchemaPath = path.join(
            __dirname,
            "agentcore-tools/pubmed-search/tool-schema.json"
        );

        // Add CDK Nag suppressions
        NagSuppressions.addResourceSuppressions(
            this.pubmedLambdaFunction,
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
        const schemaPath = path.join(__dirname, "agentcore-tools/pubmed-search/tool-schema.json");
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
            name: "PubMedSearchTool",
            description: "PubMed Literature Search Tool for biomedical research and drug discovery",
            targetType: "lambda",
            lambdaArn: this.pubmedLambdaArn,
            toolSchema: this.getToolSchema(),
        };
    }
}
