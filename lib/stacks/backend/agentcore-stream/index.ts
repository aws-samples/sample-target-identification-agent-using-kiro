/**
 * AgentCore Stream Construct
 *
 * CDK construct that creates Lambda Function URL with response streaming
 * for invoking the unified-research-agent and streaming responses to frontend.
 */

import { Duration } from "aws-cdk-lib";
import { IRole } from "aws-cdk-lib/aws-iam";
import { Effect, PolicyStatement } from "aws-cdk-lib/aws-iam";
import { Runtime as LambdaRuntime } from "aws-cdk-lib/aws-lambda";
import { NodejsFunction } from "aws-cdk-lib/aws-lambda-nodejs";
import {
    FunctionUrl,
    FunctionUrlAuthType,
    HttpMethod,
    InvokeMode,
} from "aws-cdk-lib/aws-lambda";
import * as agentcore from "@aws-cdk/aws-bedrock-agentcore-alpha";
import { Construct } from "constructs";
import { join } from "path";

export interface AgentcoreStreamProps {
    /**
     * The AgentCore Runtime construct (preferred over agentRuntimeArn)
     */
    agentRuntime?: agentcore.Runtime;

    /**
     * ARN of the AgentCore Runtime for the unified-research-agent
     * @deprecated Use agentRuntime instead for better type safety and automatic permission grants
     */
    agentRuntimeArn?: string;

    /**
     * Cognito Identity Pool authenticated role that needs permission to invoke the Function URL
     */
    identityPoolAuthenticatedRole: IRole;

    /**
     * Allowed origins for CORS configuration
     */
    allowedOrigins: string[];

    /**
     * Name of the Memory Save Lambda function (optional)
     */
    memorySaveFunctionName?: string;
}

/**
 * Construct for AgentCore streaming infrastructure
 * 
 * Creates:
 * - Lambda function with response streaming enabled
 * - Function URL with CORS and SigV4 authentication
 * - IAM permissions for AgentCore invocation
 */
export class AgentcoreStream extends Construct {
    /**
     * The Function URL for the streaming Lambda
     */
    public readonly functionUrl: FunctionUrl;

    /**
     * The Lambda function URL as a string
     */
    public readonly url: string;

    constructor(scope: Construct, id: string, props: AgentcoreStreamProps) {
        super(scope, id);

        const {
            agentRuntime,
            agentRuntimeArn,
            identityPoolAuthenticatedRole,
            allowedOrigins,
            memorySaveFunctionName,
        } = props;

        // Determine the runtime ARN from either the Runtime construct or the string ARN
        const runtimeArn = agentRuntime?.agentRuntimeArn ?? agentRuntimeArn;

        if (!runtimeArn) {
            throw new Error(
                "Either agentRuntime or agentRuntimeArn must be provided"
            );
        }

        // Create Lambda function with streaming support
        const streamFunction = new NodejsFunction(this, "streamFunction", {
            entry: join(__dirname, "stream-function.ts"),
            runtime: LambdaRuntime.NODEJS_22_X,
            timeout: Duration.minutes(15), // Long timeout for extended conversations
            memorySize: 1024,
            environment: {
                AGENTCORE_RUNTIME_ARN: runtimeArn,
                ...(memorySaveFunctionName && {
                    MEMORY_SAVE_FUNCTION_NAME: memorySaveFunctionName,
                }),
            },
            bundling: {
                externalModules: ["@aws-sdk/*"], // Use Lambda runtime SDK
                minify: true,
                sourceMap: false,
            },
        });

        // Grant permission to invoke AgentCore Runtime
        // Always add explicit policy to ensure correct resource ARN patterns are covered
        // The resource ARN format includes /runtime-endpoint/DEFAULT for invocations
        streamFunction.addToRolePolicy(
            new PolicyStatement({
                effect: Effect.ALLOW,
                actions: [
                    "bedrock-agentcore:InvokeAgentRuntime",
                    "bedrock-agentcore:InvokeAgentRuntimeForUser",
                ],
                resources: [
                    runtimeArn,
                    `${runtimeArn}/*`,
                    `${runtimeArn}/runtime-endpoint/*`,
                ],
            })
        );

        // Grant permission to invoke Memory Save Lambda (if provided)
        if (memorySaveFunctionName) {
            streamFunction.addToRolePolicy(
                new PolicyStatement({
                    effect: Effect.ALLOW,
                    actions: ["lambda:InvokeFunction"],
                    resources: [`arn:aws:lambda:*:*:function:${memorySaveFunctionName}`],
                })
            );
        }

        // Create Function URL with response streaming enabled
        this.functionUrl = streamFunction.addFunctionUrl({
            authType: FunctionUrlAuthType.AWS_IAM, // Require SigV4 authentication
            invokeMode: InvokeMode.RESPONSE_STREAM, // Enable streaming responses
            cors: {
                allowedOrigins: allowedOrigins,
                allowedMethods: [HttpMethod.POST],
                allowedHeaders: [
                    "Content-Type",
                    "Authorization",
                    "X-Amz-Date",
                    "X-Amz-Security-Token",
                    "X-Amz-User-Agent",
                    "X-Amz-Content-Sha256",
                ],
                allowCredentials: true,
                maxAge: Duration.hours(1),
            },
        });

        // Grant Identity Pool authenticated role permission to invoke Function URL
        this.functionUrl.grantInvokeUrl(identityPoolAuthenticatedRole);

        this.url = this.functionUrl.url;
    }
}
