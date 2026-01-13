import * as path from "path";
import { Duration, RemovalPolicy } from "aws-cdk-lib";
import * as agentcore from "@aws-cdk/aws-bedrock-agentcore-alpha";
import * as apigateway from "aws-cdk-lib/aws-apigateway";
import * as cognito from "aws-cdk-lib/aws-cognito";
import * as ec2 from "aws-cdk-lib/aws-ec2";
import * as events from "aws-cdk-lib/aws-events";
import * as targets from "aws-cdk-lib/aws-events-targets";
import * as iam from "aws-cdk-lib/aws-iam";
import * as logs from "aws-cdk-lib/aws-logs";
import * as s3 from "aws-cdk-lib/aws-s3";
import * as ssm from "aws-cdk-lib/aws-ssm";
import * as wafv2 from "aws-cdk-lib/aws-wafv2";
import { NagSuppressions } from "cdk-nag";
import { Construct } from "constructs";
import { CommonPythonFunction } from "../../../common/constructs/lambda";

export interface AgentcoreMemoryProps {
    /**
     * Optional name for the memory resource
     * @default "TargetID_Research_Memory"
     */
    memoryName?: string;

    /**
     * Optional description for the memory resource
     * @default "Conversation history storage for pharmaceutical research sessions"
     */
    description?: string;

    /**
     * Event retention period in days
     * @default 365
     */
    retentionDays?: number;

    /**
     * Cleanup retention period in days (for automatic session deletion)
     * @default 30
     */
    cleanupRetentionDays?: number;

    /**
     * Cognito User Pool for API authorization
     */
    userPool: cognito.IUserPool;

    /**
     * Allowed origins for CORS
     */
    allowedOrigins: string[];

    /**
     * WAF Web ACL ARN for API protection
     */
    webAclArn: string;

    /**
     * S3 bucket for archived session PDFs
     */
    storageBucket: s3.IBucket;

    /**
     * Optional VPC for Lambda network configuration
     */
    vpc?: ec2.IVpc;

    /**
     * Optional security group for Lambda network configuration
     */
    securityGroup?: ec2.ISecurityGroup;
}

export class AgentcoreMemory extends Construct {
    /**
     * The Memory L2 construct
     */
    public readonly memory: agentcore.Memory;

    /**
     * The memory ID
     */
    public readonly memoryId: string;

    /**
     * The API Gateway for memory operations
     */
    public readonly api: apigateway.RestApi;

    /**
     * Lambda function for listing sessions
     */
    public readonly listSessionsFunction: CommonPythonFunction;

    /**
     * Lambda function for getting session events
     */
    public readonly getEventsFunction: CommonPythonFunction;

    /**
     * Lambda function for deleting sessions
     */
    public readonly deleteSessionFunction: CommonPythonFunction;

    /**
     * Lambda function for saving conversation turns (async invocation from streaming Lambda)
     */
    public readonly saveConversationFunction: CommonPythonFunction;

    /**
     * Lambda function for archiving completed sessions to PDF
     */
    public readonly archiveSessionFunction: CommonPythonFunction;

    /**
     * Lambda function for generating presigned URLs for archived PDFs
     */
    public readonly getPdfUrlFunction: CommonPythonFunction;

    /**
     * Lambda function for cleaning up old sessions
     */
    public readonly cleanupOldSessionsFunction: CommonPythonFunction;

    /**
     * SSM parameter storing memory ID
     */
    public readonly memoryIdParameter: ssm.StringParameter;

    constructor(scope: Construct, id: string, props: AgentcoreMemoryProps) {
        super(scope, id);

        const memoryName = props?.memoryName ?? "TargetID_Research_Memory";
        const description =
            props?.description ?? "Conversation history storage for pharmaceutical research sessions";
        const retentionDays = props?.retentionDays ?? 365;
        const cleanupRetentionDays = props?.cleanupRetentionDays ?? 30;

        // Create Memory resource with short-term storage
        this.memory = new agentcore.Memory(this, "Memory", {
            memoryName: memoryName,
            description: description,
            // Short-term memory with configurable expiration (7-365 days)
            expirationDuration: Duration.days(retentionDays),
        });

        this.memoryId = this.memory.memoryId;

        // Store memory ID in SSM Parameter Store
        this.memoryIdParameter = new ssm.StringParameter(this, "MemoryIdParameter", {
            parameterName: "/agentcore/memory_id",
            stringValue: this.memoryId,
            description: "AgentCore Memory ID for conversation history storage",
        });

        // Create Lambda functions for memory API using CommonPythonFunction for dependency bundling
        const lambdaEnvironment = {
            AGENTCORE_MEMORY_ID: this.memoryId,
        };

        const lambdaVpcConfig =
            props?.vpc && props?.securityGroup
                ? {
                      vpc: props.vpc,
                      vpcSubnets: { subnetType: ec2.SubnetType.PRIVATE_WITH_EGRESS },
                      securityGroups: [props.securityGroup],
                  }
                : {};

        // List Sessions Lambda
        this.listSessionsFunction = new CommonPythonFunction(this, "ListSessionsFunction", {
            entry: path.join(__dirname),
            index: "list-sessions-function.py",
            handler: "handler",
            functionName: "agentcore-memory-list-sessions",
            memorySize: 512,
            timeout: Duration.seconds(30),
            description: "List all research sessions for authenticated user",
            environment: lambdaEnvironment,
            ...lambdaVpcConfig,
        });

        // Get Events Lambda
        this.getEventsFunction = new CommonPythonFunction(this, "GetEventsFunction", {
            entry: path.join(__dirname),
            index: "get-session-events-function.py",
            handler: "handler",
            functionName: "agentcore-memory-get-events",
            memorySize: 512,
            timeout: Duration.seconds(30),
            description: "Get conversation history for a specific session",
            environment: lambdaEnvironment,
            ...lambdaVpcConfig,
        });

        // Delete Session Lambda
        this.deleteSessionFunction = new CommonPythonFunction(this, "DeleteSessionFunction", {
            entry: path.join(__dirname),
            index: "delete-session-function.py",
            handler: "handler",
            functionName: "agentcore-memory-delete-session",
            memorySize: 512,
            timeout: Duration.seconds(60),
            description: "Delete a research session from AgentCore Memory",
            environment: lambdaEnvironment,
            ...lambdaVpcConfig,
        });

        // Save Conversation Lambda (for async invocation from streaming Lambda)
        this.saveConversationFunction = new CommonPythonFunction(this, "SaveConversationFunction", {
            entry: path.join(__dirname),
            index: "save-conversation-function.py",
            handler: "handler",
            functionName: "agentcore-memory-save-conversation",
            memorySize: 512,
            timeout: Duration.seconds(30),
            description: "Save conversation turn to AgentCore Memory (async)",
            environment: lambdaEnvironment,
            ...lambdaVpcConfig,
        });

        // Archive Session Lambda (for archiving completed sessions to PDF)
        this.archiveSessionFunction = new CommonPythonFunction(this, "ArchiveSessionFunction", {
            entry: path.join(__dirname),
            index: "archive-session-function.py",
            handler: "handler",
            functionName: "agentcore-memory-archive-session",
            memorySize: 1024,
            timeout: Duration.seconds(120),
            description: "Archive completed research session to PDF",
            environment: {
                ...lambdaEnvironment,
                ARCHIVE_BUCKET_NAME: props.storageBucket.bucketName,
            },
            ...lambdaVpcConfig,
        });

        // Get PDF URL Lambda (for generating presigned URLs for archived PDFs)
        this.getPdfUrlFunction = new CommonPythonFunction(this, "GetPdfUrlFunction", {
            entry: path.join(__dirname),
            index: "get-pdf-url-function.py",
            handler: "handler",
            functionName: "agentcore-memory-get-pdf-url",
            memorySize: 256,
            timeout: Duration.seconds(10),
            description: "Generate presigned URL for archived PDF",
            environment: {
                ARCHIVE_BUCKET_NAME: props.storageBucket.bucketName,
            },
            ...lambdaVpcConfig,
        });

        // Cleanup Old Sessions Lambda (for automatic deletion of old sessions)
        this.cleanupOldSessionsFunction = new CommonPythonFunction(
            this,
            "CleanupOldSessionsFunction",
            {
                entry: path.join(__dirname),
                index: "cleanup-old-sessions-function.py",
                handler: "handler",
                functionName: "agentcore-memory-cleanup-old-sessions",
                memorySize: 512,
                timeout: Duration.minutes(15),
                description: "Automatically cleanup sessions older than retention period",
                environment: {
                    ...lambdaEnvironment,
                    USER_POOL_ID: props.userPool.userPoolId,
                    RETENTION_DAYS: cleanupRetentionDays.toString(),
                },
                ...lambdaVpcConfig,
            }
        );

        // Grant IAM permissions to Lambda functions
        this.grantReadPermissions(this.listSessionsFunction);
        this.grantReadPermissions(this.getEventsFunction);

        // Delete function needs additional permissions
        this.deleteSessionFunction.addToRolePolicy(
            new iam.PolicyStatement({
                effect: iam.Effect.ALLOW,
                actions: [
                    "bedrock-agentcore:ListSessions",
                    "bedrock-agentcore:ListEvents",
                    "bedrock-agentcore:DeleteEvent",
                ],
                resources: [this.memory.memoryArn],
            })
        );

        // Save conversation function needs create and list permissions
        this.grantSavePermissions(this.saveConversationFunction);

        // Archive function needs read, delete, and create permissions
        this.grantReadPermissions(this.archiveSessionFunction);
        this.archiveSessionFunction.addToRolePolicy(
            new iam.PolicyStatement({
                effect: iam.Effect.ALLOW,
                actions: ["bedrock-agentcore:DeleteEvent", "bedrock-agentcore:CreateEvent"],
                resources: [this.memory.memoryArn],
            })
        );

        // Grant S3 PutObject permission for archived sessions
        props.storageBucket.grantPut(this.archiveSessionFunction, "archived-sessions/*");

        // Grant S3 GetObject permission for PDF URL generation
        props.storageBucket.grantRead(this.getPdfUrlFunction, "archived-sessions/*");

        // Cleanup function needs read and delete permissions for all users
        this.grantReadPermissions(this.cleanupOldSessionsFunction);
        this.cleanupOldSessionsFunction.addToRolePolicy(
            new iam.PolicyStatement({
                effect: iam.Effect.ALLOW,
                actions: ["bedrock-agentcore:DeleteEvent", "bedrock-agentcore:ListSessions"],
                resources: [this.memory.memoryArn],
            })
        );

        // Grant Cognito read permission for cleanup function to list users
        this.cleanupOldSessionsFunction.addToRolePolicy(
            new iam.PolicyStatement({
                effect: iam.Effect.ALLOW,
                actions: ["cognito-idp:ListUsers"],
                resources: [props.userPool.userPoolArn],
            })
        );

        // Grant CloudWatch PutMetricData permissions to all Lambdas
        [
            this.listSessionsFunction,
            this.getEventsFunction,
            this.deleteSessionFunction,
            this.saveConversationFunction,
            this.archiveSessionFunction,
            this.getPdfUrlFunction,
            this.cleanupOldSessionsFunction,
        ].forEach((fn) => {
            fn.addToRolePolicy(
                new iam.PolicyStatement({
                    effect: iam.Effect.ALLOW,
                    actions: ["cloudwatch:PutMetricData"],
                    resources: ["*"],
                })
            );
        });

        // Create API Gateway with logging
        this.api = new apigateway.RestApi(this, "MemoryApi", {
            restApiName: "agentcore-memory-api",
            description: "API Gateway for AgentCore Memory operations",
            defaultCorsPreflightOptions: {
                allowOrigins: props.allowedOrigins,
                allowMethods: ["GET", "POST", "DELETE", "OPTIONS"],
                allowHeaders: ["Content-Type", "Authorization"],
            },
            deployOptions: {
                accessLogDestination: new apigateway.LogGroupLogDestination(
                    new logs.LogGroup(this, "MemoryApiLogGroup", {
                        removalPolicy: RemovalPolicy.DESTROY,
                        retention: logs.RetentionDays.THREE_MONTHS,
                    })
                ),
                loggingLevel: apigateway.MethodLoggingLevel.ERROR,
                metricsEnabled: true,
                dataTraceEnabled: false,
            },
            cloudWatchRole: true,
            cloudWatchRoleRemovalPolicy: RemovalPolicy.DESTROY,
        });

        // Create Cognito authorizer
        const authorizer = new apigateway.CognitoUserPoolsAuthorizer(this, "MemoryAuthorizer", {
            cognitoUserPools: [props.userPool],
            authorizerName: "memory-api-authorizer",
        });

        // Create API routes
        const memory = this.api.root.addResource("memory");
        const sessions = memory.addResource("sessions");

        // GET /memory/sessions - List sessions
        sessions.addMethod("GET", new apigateway.LambdaIntegration(this.listSessionsFunction), {
            authorizer: authorizer,
            authorizationType: apigateway.AuthorizationType.COGNITO,
        });

        // GET /memory/sessions/{sessionId}/events - Get session events
        const sessionResource = sessions.addResource("{sessionId}");
        const eventsResource = sessionResource.addResource("events");
        eventsResource.addMethod(
            "GET",
            new apigateway.LambdaIntegration(this.getEventsFunction),
            {
                authorizer: authorizer,
                authorizationType: apigateway.AuthorizationType.COGNITO,
            }
        );

        // DELETE /memory/sessions/{sessionId} - Delete session
        sessionResource.addMethod(
            "DELETE",
            new apigateway.LambdaIntegration(this.deleteSessionFunction),
            {
                authorizer: authorizer,
                authorizationType: apigateway.AuthorizationType.COGNITO,
            }
        );

        // POST /memory/sessions/{sessionId}/archive - Archive session to PDF
        const archiveResource = sessionResource.addResource("archive");
        archiveResource.addMethod(
            "POST",
            new apigateway.LambdaIntegration(this.archiveSessionFunction),
            {
                authorizer: authorizer,
                authorizationType: apigateway.AuthorizationType.COGNITO,
            }
        );

        // GET /memory/sessions/{sessionId}/pdf-url - Get presigned URL for archived PDF
        const pdfUrlResource = sessionResource.addResource("pdf-url");
        pdfUrlResource.addMethod(
            "GET",
            new apigateway.LambdaIntegration(this.getPdfUrlFunction),
            {
                authorizer: authorizer,
                authorizationType: apigateway.AuthorizationType.COGNITO,
            }
        );

        // Associate API with WAF Web ACL
        new wafv2.CfnWebACLAssociation(this, "WebACLAssociation", {
            resourceArn: this.api.deploymentStage.stageArn,
            webAclArn: props.webAclArn,
        });

        // Create EventBridge Rule to trigger cleanup function daily at 2 AM UTC
        const cleanupRule = new events.Rule(this, "CleanupOldSessionsRule", {
            ruleName: "agentcore-memory-cleanup-old-sessions",
            description: `Automatically cleanup sessions older than ${cleanupRetentionDays} days`,
            schedule: events.Schedule.cron({
                minute: "0",
                hour: "2",
                day: "*",
                month: "*",
                year: "*",
            }),
        });

        // Add cleanup Lambda as target
        cleanupRule.addTarget(new targets.LambdaFunction(this.cleanupOldSessionsFunction));

        // Add CDK Nag suppressions
        NagSuppressions.addResourceSuppressions(
            [
                this.listSessionsFunction,
                this.getEventsFunction,
                this.deleteSessionFunction,
                this.saveConversationFunction,
                this.archiveSessionFunction,
                this.getPdfUrlFunction,
                this.cleanupOldSessionsFunction,
            ],
            [
                {
                    id: "AwsSolutions-IAM4",
                    reason: "Lambda functions require managed policies for VPC access and basic execution",
                },
                {
                    id: "AwsSolutions-IAM5",
                    reason: "CloudWatch PutMetricData requires wildcard resource for metric namespace access",
                },
            ],
            true
        );

        NagSuppressions.addResourceSuppressions(
            this.api,
            [
                {
                    id: "AwsSolutions-IAM4",
                    reason: "API Gateway requires managed policies for CloudWatch logging",
                },
                {
                    id: "AwsSolutions-APIG2",
                    reason: "Request validation is handled by Lambda functions",
                },
                {
                    id: "AwsSolutions-APIG4",
                    reason: "API Gateway uses Cognito authorizer for authentication",
                },
                {
                    id: "AwsSolutions-COG4",
                    reason: "API Gateway uses Cognito User Pool authorizer",
                },
            ],
            true
        );
    }

    /**
     * Grant memory save permissions to a Lambda function
     */
    public grantSavePermissions(fn: CommonPythonFunction): void {
        fn.addToRolePolicy(
            new iam.PolicyStatement({
                effect: iam.Effect.ALLOW,
                actions: ["bedrock-agentcore:CreateEvent", "bedrock-agentcore:ListEvents"],
                resources: [this.memory.memoryArn],
            })
        );
    }

    /**
     * Grant memory read permissions to a Lambda function
     */
    public grantReadPermissions(fn: CommonPythonFunction): void {
        fn.addToRolePolicy(
            new iam.PolicyStatement({
                effect: iam.Effect.ALLOW,
                actions: [
                    "bedrock-agentcore:ListSessions",
                    "bedrock-agentcore:ListEvents",
                    "bedrock-agentcore:GetEvent",
                ],
                resources: [this.memory.memoryArn],
            })
        );
    }
}
