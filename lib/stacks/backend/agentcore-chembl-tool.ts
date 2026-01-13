import { Duration, RemovalPolicy } from "aws-cdk-lib";
import { SecurityGroup, SubnetType, Vpc } from "aws-cdk-lib/aws-ec2";
import { LogGroup, RetentionDays } from "aws-cdk-lib/aws-logs";
import { NagSuppressions } from "cdk-nag";
import { Construct } from "constructs";
import * as path from "path";
import { CommonNodejsFunction } from "../../common/constructs/lambda";

interface AgentcoreChemblToolProps {
    vpc?: Vpc;
    securityGroup?: SecurityGroup;
}

export class AgentcoreChemblTool extends Construct {
    public readonly chemblLambdaFunction: CommonNodejsFunction;
    public readonly chemblLambdaArn: string;
    public readonly toolSchemaPath: string;

    constructor(scope: Construct, id: string, props: AgentcoreChemblToolProps = {}) {
        super(scope, id);

        const { vpc, securityGroup } = props;

        // Create the ChEMBL chemical database Lambda function for Agentcore Gateway
        this.chemblLambdaFunction = new CommonNodejsFunction(this, "chemblLambdaFunction", {
            entry: path.join(__dirname, "agentcore-tools/chembl/index.ts"),
            description: "ChEMBL Chemical Database Tool for Amazon Bedrock Agentcore Gateway",
            functionName: "agentcore-chembl-chemical-tool",
            environment: {
                LOG_LEVEL: "INFO",
                CHEMBL_API_BASE_URL: "https://www.ebi.ac.uk/chembl/api/data",
                CHEMBL_API_TIMEOUT: "30000",
                CHEMBL_USER_AGENT: "ChEMBL-MCP-Server/1.0.0",
            },
            memorySize: 1024,
            timeout: Duration.minutes(5), // ChEMBL API can be slow for complex queries
            ...(vpc && {
                vpc,
                vpcSubnets: {
                    subnetType: SubnetType.PRIVATE_WITH_EGRESS,
                },
                securityGroups: [securityGroup!],
            }),
        });

        // Create CloudWatch Log Group with proper retention
        new LogGroup(this, "chemblLambdaLogGroup", {
            logGroupName: `/aws/lambda/${this.chemblLambdaFunction.functionName}`,
            retention: RetentionDays.THREE_MONTHS,
            removalPolicy: RemovalPolicy.DESTROY,
        });

        // Store the Lambda ARN for Agentcore Gateway configuration
        this.chemblLambdaArn = this.chemblLambdaFunction.functionArn;

        // Store the tool schema path for reference
        this.toolSchemaPath = path.join(__dirname, "agentcore-tools/chembl/tool-schema.json");

        // Add CDK Nag suppressions
        NagSuppressions.addResourceSuppressions(
            this.chemblLambdaFunction,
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
        const schemaPath = path.join(__dirname, "agentcore-tools/chembl/tool-schema.json");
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
            name: "ChEMBLChemicalTool",
            description:
                "ChEMBL Chemical Database Tool for drug discovery and chemical analysis",
            targetType: "lambda",
            lambdaArn: this.chemblLambdaArn,
            toolSchema: this.getToolSchema(),
        };
    }
}