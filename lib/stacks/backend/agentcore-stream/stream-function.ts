/**
 * Lambda Streaming Function for AgentCore Integration
 * 
 * Invokes the unified-research-agent via AWS Bedrock AgentCore and streams
 * SSE responses directly back to the client using Lambda response streaming.
 * 
 * Flow:
 * 1. Receive chat request with request_id and message
 * 2. Invoke AgentCore Runtime with the unified-research-agent
 * 3. Stream SSE response directly to client without modification
 */

import { BedrockAgentCore, InvokeAgentRuntimeCommand } from "@aws-sdk/client-bedrock-agentcore";
import { Lambda } from "@aws-sdk/client-lambda";
import type { APIGatewayProxyEventV2 } from "aws-lambda";
import { Readable } from "node:stream";
import { pipeline } from "node:stream/promises";

const bedrockAgentCoreClient = new BedrockAgentCore();
const lambdaClient = new Lambda();
const AGENTCORE_RUNTIME_ARN = process.env.AGENTCORE_RUNTIME_ARN!;
const MEMORY_SAVE_FUNCTION_NAME = process.env.MEMORY_SAVE_FUNCTION_NAME!;

interface StreamRequest {
    request_id: string;
    message: string;
    session_id: string;  // NEW: Session ID for conversation persistence
    user_id: string;     // NEW: User ID from Cognito
    research_name?: string;  // Optional: Research name for session metadata
}

/**
 * Lambda handler with response streaming enabled
 * Uses awslambda.streamifyResponse to enable SSE streaming
 */
export const handler = awslambda.streamifyResponse(
    async (event: APIGatewayProxyEventV2, responseStream) => {
        try {
            // Parse and validate request body
            const body: StreamRequest = JSON.parse(event.body || "{}");
            const { request_id, message, session_id, user_id, research_name } = body;

            // Validate required fields
            if (!request_id || !message || !session_id || !user_id) {
                throw new Error("Missing required fields: request_id, message, session_id, and user_id");
            }

            console.log(`Processing request ${request_id} for session ${session_id} with message length: ${message.length}`);
            console.log(`Research name received: ${research_name || 'NOT PROVIDED'}`);

            // Log payload details for debugging
            const agentPayload = {
                prompt: message,
                session_id: session_id,  // Pass to agent for memory config
                user_id: user_id         // Pass to agent for memory config
            };
            console.log('🔍 STREAM FUNCTION - Sending to AgentCore:');
            console.log(`   prompt length: ${message.length}`);
            console.log(`   runtimeSessionId (context): ${session_id}`);
            console.log(`   payload.session_id: ${session_id}`);
            console.log(`   payload.user_id: ${user_id}`);
            console.log(`   Full payload: ${JSON.stringify(agentPayload)}`);

            // Invoke AgentCore Runtime with the unified-research-agent
            // IMPORTANT: AgentCore may strip session_id/user_id from payload if they match reserved names
            // Solution: Embed them in the prompt or use different field names
            const fullPayload = {
                prompt: message,
                // Use metadata field to pass session context (AgentCore won't strip this)
                metadata: {
                    session_id: session_id,
                    user_id: user_id
                },
                // Also try direct fields (may be stripped by AgentCore)
                session_id: session_id,
                user_id: user_id
            };
            
            console.log('📤 Actual payload being sent:', JSON.stringify(fullPayload));
            
            const output = await bedrockAgentCoreClient.send(
                new InvokeAgentRuntimeCommand({
                    agentRuntimeArn: AGENTCORE_RUNTIME_ARN,
                    runtimeSessionId: session_id,      // Sets X-Amzn-Bedrock-AgentCore-Runtime-Session-Id header
                    runtimeUserId: user_id,             // Sets X-Amzn-Bedrock-AgentCore-Runtime-User-Id header
                    payload: new TextEncoder().encode(JSON.stringify(fullPayload)),
                })
            );

            // Validate response stream exists
            if (!output.response) {
                throw new Error("No response stream from AgentCore");
            }

            console.log(`AgentCore invoked successfully for request ${request_id}`);

            // Collect agent response for memory save (clean text only)
            let agentResponse = "";
            let sseBuffer = "";

            // Convert AsyncIterable to Readable stream and format as SSE
            const agentStream = Readable.from(
                (async function* () {
                    const decoder = new TextDecoder();
                    for await (const chunk of output.response as AsyncIterable<Uint8Array>) {
                        // Decode the chunk to text
                        const text = decoder.decode(chunk, { stream: true });

                        // Add to SSE buffer for parsing complete messages
                        sseBuffer += text;

                        // Process complete SSE messages (ending with \n\n)
                        const messages = sseBuffer.split('\n\n');
                        // Keep incomplete message in buffer
                        sseBuffer = messages.pop() || '';

                        for (const message of messages) {
                            if (message.startsWith('data: ')) {
                                // Extract content after "data: "
                                const dataContent = message.substring(6);

                                // Try to parse as JSON (AgentCore sends JSON-encoded strings)
                                try {
                                    const parsed = JSON.parse(dataContent);
                                    // If it's a string, add it to agent response
                                    if (typeof parsed === 'string') {
                                        agentResponse += parsed;
                                    } else if (typeof parsed === 'object' && parsed.content) {
                                        // If it's an object with content field
                                        agentResponse += parsed.content;
                                    }
                                } catch {
                                    // Not JSON, use raw content
                                    agentResponse += dataContent;
                                }
                            }
                        }

                        // Pass through the original chunk unchanged for streaming to client
                        yield chunk;
                    }

                    // Process any remaining buffer content
                    if (sseBuffer.startsWith('data: ')) {
                        const dataContent = sseBuffer.substring(6);
                        try {
                            const parsed = JSON.parse(dataContent);
                            if (typeof parsed === 'string') {
                                agentResponse += parsed;
                            } else if (typeof parsed === 'object' && parsed.content) {
                                agentResponse += parsed.content;
                            }
                        } catch {
                            agentResponse += dataContent;
                        }
                    }
                })()
            );

            // Pipe AgentCore stream to Lambda response stream
            await pipeline(agentStream, responseStream);

            console.log(`Stream completed for request ${request_id}`);

            // After streaming completes, save to memory asynchronously (fire-and-forget)
            if (MEMORY_SAVE_FUNCTION_NAME) {
                const memorySavePayload = {
                    session_id,
                    user_id,
                    user_message: message,
                    agent_response: agentResponse,
                    research_name  // Pass research name to memory save
                };
                console.log(`Invoking memory save function: ${MEMORY_SAVE_FUNCTION_NAME}`);
                console.log(`Memory save payload:`, JSON.stringify(memorySavePayload));
                lambdaClient.invoke({
                    FunctionName: MEMORY_SAVE_FUNCTION_NAME,
                    InvocationType: 'Event',  // Async invocation
                    Payload: JSON.stringify(memorySavePayload)
                }).catch(err => {
                    console.error('Failed to invoke memory save function:', err);
                    // Don't fail the request - memory save is non-critical
                });
            } else {
                console.warn('Memory save function not configured - conversation will not be persisted');
            }
        } catch (error) {
            console.error("Error in stream function:", error);

            // Write error to response stream
            const errorMessage = error instanceof Error ? error.message : "Unknown error";
            responseStream.write(
                `data: ${JSON.stringify({ event_type: "error", error_message: errorMessage })}\n\n`
            );
            responseStream.end();
        }
    }
);
