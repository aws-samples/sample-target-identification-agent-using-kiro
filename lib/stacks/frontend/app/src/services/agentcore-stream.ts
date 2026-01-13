/**
 * AgentCore Stream Service
 * 
 * Handles streaming communication with the unified-research-agent via Lambda Function URL.
 * 
 * Features:
 * - AWS SigV4 request signing using Cognito Identity Pool credentials
 * - Server-Sent Events (SSE) parsing
 * - Real-time event callbacks
 * - Stream cancellation support
 */

import { Sha256 } from "@aws-crypto/sha256-js";
import { HttpRequest } from "@aws-sdk/protocol-http";
import { SignatureV4 } from "@aws-sdk/signature-v4";
import { fetchAuthSession } from "aws-amplify/auth";

/**
 * Event types emitted by the unified-research-agent
 */
export interface AgentEvent {
    event_type: "reasoning" | "response" | "tool_use" | "complete" | "error";
    text?: string;           // For reasoning events
    content?: string;        // For response events
    tool_name?: string;      // For tool_use events
    tool_input?: unknown;    // For tool_use events
    error_message?: string;  // For error events
}

/**
 * Stream events from the unified-research-agent
 * 
 * This function:
 * 1. Obtains AWS credentials from Cognito Identity Pool
 * 2. Signs the request using AWS Signature V4
 * 3. Makes a streaming POST request to the Lambda Function URL
 * 4. Parses Server-Sent Events (SSE) from the response
 * 5. Invokes callbacks for each event
 * 
 * @param requestId - Unique identifier for request tracking
 * @param message - User's chat message to send to the agent
 * @param sessionId - Session ID for conversation persistence
 * @param userId - User ID from Cognito for memory isolation
 * @param onEvent - Callback invoked for each SSE event received
 * @param onError - Optional callback invoked when errors occur
 * @returns Cleanup function to abort the stream
 * 
 * @example
 * ```typescript
 * const cleanup = await streamAgentEvents(
 *   crypto.randomUUID(),
 *   "What is Herceptin?",
 *   sessionId,
 *   userId,
 *   (event) => {
 *     if (event.event_type === "response") {
 *       console.log(event.content);
 *     }
 *   },
 *   (error) => console.error(error)
 * );
 * 
 * // Later, to cancel the stream:
 * cleanup();
 * ```
 */
export async function streamAgentEvents(
    requestId: string,
    message: string,
    sessionId: string,
    userId: string,
    onEvent: (event: AgentEvent) => void,
    onError?: (error: unknown) => void,
    researchName?: string
): Promise<() => void> {
    let abortController: AbortController | null = new AbortController();
    let reader: ReadableStreamDefaultReader<Uint8Array> | null = null;

    try {
        // STEP 1: Get AWS credentials from Cognito Identity Pool
        const session = await fetchAuthSession();
        const credentials = session.credentials;

        if (!credentials) {
            throw new Error("No credentials available. Please ensure you are logged in.");
        }

        const streamUrl = import.meta.env.VITE_STREAM_FUNCTION_URL;
        if (!streamUrl) {
            throw new Error("VITE_STREAM_FUNCTION_URL environment variable is not set");
        }

        const url = new URL(streamUrl);
        
        console.log('[AgentCore Stream] Preparing request with research_name:', researchName);
        
        const body = JSON.stringify({ 
            request_id: requestId, 
            message,
            session_id: sessionId,
            user_id: userId,
            research_name: researchName
        });
        
        console.log('[AgentCore Stream] Request body:', body);

        // STEP 2: Create HTTP request for signing
        const request = new HttpRequest({
            method: "POST",
            protocol: url.protocol,
            hostname: url.hostname,
            path: url.pathname,
            headers: {
                "Content-Type": "application/json",
                host: url.hostname,
            },
            body,
        });

        // STEP 3: Sign request with AWS Signature V4
        const signer = new SignatureV4({
            service: "lambda",
            region: import.meta.env.VITE_REGION || "us-east-1",
            credentials,
            sha256: Sha256,
        });

        const signedRequest = await signer.sign(request);

        // STEP 4: Make streaming request
        const response = await fetch(url.toString(), {
            method: "POST",
            headers: signedRequest.headers as HeadersInit,
            body: signedRequest.body,
            signal: abortController.signal,
        });

        if (!response.ok) {
            throw new Error(`Stream request failed with status ${response.status}: ${response.statusText}`);
        }

        if (!response.body) {
            throw new Error("No response body received from stream");
        }

        // STEP 5: Parse SSE stream
        reader = response.body.getReader();
        const decoder = new TextDecoder();
        let buffer = "";

        const processStream = async () => {
            try {
                while (true) {
                    const { done, value } = await reader!.read();
                    
                    if (done) {
                        // Stream completed - send completion event
                        onEvent({ event_type: "complete" });
                        break;
                    }

                    // Decode chunk and add to buffer
                    buffer += decoder.decode(value, { stream: true });

                    // Process complete SSE messages (lines ending with \n)
                    const lines = buffer.split("\n");
                    buffer = lines.pop() || ""; // Keep incomplete line in buffer

                    for (const line of lines) {
                        if (line.startsWith("data: ")) {
                            try {
                                const dataStr = line.slice(6); // Remove "data: " prefix

                                // Try to parse as JSON first
                                try {
                                    const parsed = JSON.parse(dataStr);
                                    
                                    // Check if it's a structured event object with event_type
                                    if (typeof parsed === 'object' && parsed !== null && 'event_type' in parsed) {
                                        onEvent(parsed as AgentEvent);
                                    } else if (typeof parsed === 'string') {
                                        // It's a JSON string (e.g., "Hello"), treat as response content
                                        onEvent({
                                            event_type: "response",
                                            content: parsed
                                        });
                                    }
                                } catch {
                                    // If not JSON, treat as plain text response content
                                    if (dataStr.trim()) {
                                        onEvent({
                                            event_type: "response",
                                            content: dataStr
                                        });
                                    }
                                }
                            } catch (parseError) {
                                console.error("Failed to parse SSE event:", parseError, "Line:", line);
                                // Continue processing other events
                            }
                        }
                    }
                }
            } catch (error) {
                if (error instanceof Error && error.name === "AbortError") {
                    // Stream was intentionally aborted, not an error
                    console.log("Stream aborted by user");
                } else {
                    // Actual error occurred
                    if (onError) onError(error);
                }
            }
        };

        // Start processing stream asynchronously
        processStream();
    } catch (error) {
        // Error during setup (credentials, signing, or initial request)
        if (onError) onError(error);
    }

    // Return cleanup function to abort the stream
    return () => {
        if (abortController) {
            abortController.abort();
            abortController = null;
        }
        if (reader) {
            reader.cancel();
            reader = null;
        }
    };
}
