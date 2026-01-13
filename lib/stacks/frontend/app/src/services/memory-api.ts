/**
 * Memory API Service
 * 
 * Provides functions to interact with AgentCore Memory for conversation history.
 * Uses AWS Amplify API for authenticated requests to the Memory API Lambda functions.
 */

import { get } from 'aws-amplify/api';

export interface ConversationMessage {
  role: 'user' | 'assistant';
  content: string;
  timestamp: string;
}

export interface ResearchSession {
  sessionId: string;
  actorId: string;
  firstEventTimestamp: string;
  lastEventTimestamp: string;
  eventCount: number;
  researchName?: string;  // Optional research name from session metadata
  status?: 'in_progress' | 'completed';  // Optional session status
  archivedPdfKey?: string;  // Optional S3 key for archived PDF
}

/**
 * Fetch conversation history for a session
 * 
 * @param sessionId - The UUID of the research session
 * @returns Array of conversation messages in chronological order
 * @throws Error if the API call fails
 */
export async function getConversationHistory(
  sessionId: string
): Promise<ConversationMessage[]> {
  // Check if Memory API is configured
  const memoryApiUrl = import.meta.env.VITE_MEMORY_API_URL;
  console.log('[Memory API] VITE_MEMORY_API_URL:', memoryApiUrl ? 'configured' : 'NOT configured');

  if (!memoryApiUrl) {
    console.warn('[Memory API] Memory API not configured, returning empty history');
    return [];
  }

  try {
    console.log(`[Memory API] Fetching conversation history for session: ${sessionId}`);

    const restOperation = get({
      apiName: 'memoryApi',
      path: `/memory/sessions/${sessionId}/events`
    });

    console.log('[Memory API] Waiting for response...');
    const { body } = await restOperation.response;
    const response = await body.json() as any;

    console.log('[Memory API] Response received:', response);

    // Check if response has events
    if (!response || !response.events || !Array.isArray(response.events)) {
      console.warn('[Memory API] No events found in response');
      return [];
    }

    // Parse events into messages
    const messages: ConversationMessage[] = [];

    for (const event of response.events) {
      if (!event.payload || !Array.isArray(event.payload)) {
        continue;
      }

      for (const payload of event.payload) {
        if (payload.conversational) {
          let content = payload.conversational.content.text;

          // Skip metadata messages (research name and status)
          if (content.startsWith('__RESEARCH_NAME__:') || content.startsWith('__SESSION_STATUS__:')) {
            continue;
          }

          // Clean up SSE formatting from old saved messages
          // Remove "data: " prefixes and parse JSON strings
          if (content.includes('data: ')) {
            // Extract all data: chunks and combine them
            const dataMatches = content.match(/data: "([^"]*)"/g);
            if (dataMatches) {
              content = dataMatches
                .map((match: string) => {
                  // Extract the content between quotes
                  const extracted = match.match(/data: "([^"]*)"/);
                  return extracted ? extracted[1] : '';
                })
                .join('');
            }
          }
          
          // Unescape newline characters and other escape sequences
          content = content
            .replace(/\\n/g, '\n')
            .replace(/\\t/g, '\t')
            .replace(/\\r/g, '\r')
            .replace(/\\"/g, '"')
            .replace(/\\\\/g, '\\');

          messages.push({
            role: payload.conversational.role.toLowerCase() as 'user' | 'assistant',
            content: content,
            timestamp: event.eventTimestamp
          });
        }
      }
    }

    console.log(`[Memory API] Loaded ${messages.length} messages for session ${sessionId}`);

    return messages;
  } catch (error) {
    console.error('[Memory API] Failed to fetch conversation history:', error);
    // Return empty array instead of throwing to allow graceful degradation
    return [];
  }
}

/**
 * List all research sessions for the current user
 * 
 * @returns Array of research sessions with metadata
 * @throws Error if the API call fails
 */
export async function listResearchSessions(): Promise<ResearchSession[]> {
  // Check if Memory API is configured
  if (!import.meta.env.VITE_MEMORY_API_URL) {
    console.warn('[Memory API] Memory API not configured, returning empty sessions list');
    return [];
  }

  console.log('[Memory API] Fetching research sessions list');

  const restOperation = get({
    apiName: 'memoryApi',
    path: '/memory/sessions'
  });
  const { body } = await restOperation.response;
  const response = await body.json() as any;

  console.log('[Memory API] Response:', response);
  console.log(`[Memory API] Loaded ${response.sessions?.length || 0} research sessions`);

  return response.sessions || [];
}

/**
 * Delete a research session
 * 
 * @param sessionId - The UUID of the research session to delete
 * @returns Promise that resolves when deletion is complete
 * @throws Error if the API call fails
 */
export async function deleteResearchSession(sessionId: string): Promise<void> {
  // Check if Memory API is configured
  if (!import.meta.env.VITE_MEMORY_API_URL) {
    console.warn('[Memory API] Memory API not configured, cannot delete session');
    throw new Error('Memory API not configured');
  }

  console.log(`[Memory API] Deleting research session: ${sessionId}`);

  const { del } = await import('aws-amplify/api');
  
  const restOperation = del({
    apiName: 'memoryApi',
    path: `/memory/sessions/${sessionId}`
  });

  await restOperation.response;

  console.log(`[Memory API] Successfully deleted session ${sessionId}`);
}

/**
 * Update research session status
 * 
 * @param sessionId - The UUID of the research session
 * @param status - The new status ('in_progress' or 'completed')
 * @returns Promise that resolves when status is updated
 * @throws Error if the API call fails
 */
export async function updateSessionStatus(
  sessionId: string,
  status: 'in_progress' | 'completed'
): Promise<void> {
  // Check if Memory API is configured
  if (!import.meta.env.VITE_MEMORY_API_URL) {
    console.warn('[Memory API] Memory API not configured, cannot update status');
    throw new Error('Memory API not configured');
  }

  console.log(`[Memory API] Updating session ${sessionId} status to ${status}`);

  const { put } = await import('aws-amplify/api');
  
  const restOperation = put({
    apiName: 'memoryApi',
    path: `/memory/sessions/${sessionId}/status`,
    options: {
      body: { status }
    }
  });

  await restOperation.response;

  console.log(`[Memory API] Successfully updated session ${sessionId} status to ${status}`);
}

/**
 * Archive a completed research session to PDF
 * This will generate a PDF, upload to S3, and delete the memory events
 * 
 * @param sessionId - The UUID of the research session
 * @returns Promise that resolves with the PDF S3 key
 * @throws Error if the API call fails
 */
export async function archiveSession(sessionId: string): Promise<string> {
  // Check if Memory API is configured
  if (!import.meta.env.VITE_MEMORY_API_URL) {
    console.warn('[Memory API] Memory API not configured, cannot archive session');
    throw new Error('Memory API not configured');
  }

  console.log(`[Memory API] Archiving session ${sessionId}`);

  const { post } = await import('aws-amplify/api');
  
  const restOperation = post({
    apiName: 'memoryApi',
    path: `/memory/sessions/${sessionId}/archive`
  });

  const { body } = await restOperation.response;
  const response = await body.json() as any;

  console.log(`[Memory API] Successfully archived session ${sessionId} to ${response.pdfKey}`);

  return response.pdfKey;
}

/**
 * Download an archived PDF from S3
 * 
 * @param pdfKey - The S3 key of the archived PDF
 * @returns Promise that resolves when download starts
 */
export async function downloadArchivedPdf(pdfKey: string): Promise<void> {
  console.log(`[Memory API] Downloading archived PDF: ${pdfKey}`);
  
  const { getUrl } = await import('aws-amplify/storage');
  
  // Extract the file path from the full key (remove "archived-sessions/" prefix if present)
  const filePath = pdfKey.startsWith('archived-sessions/') ? pdfKey : `archived-sessions/${pdfKey}`;
  
  // Get presigned URL
  const result = await getUrl({
    path: filePath,
    options: {
      bucket: 'storageBucket', // Use the configured storage bucket
      expiresIn: 3600 // URL valid for 1 hour
    }
  });
  
  // Open in new tab to trigger download
  window.open(result.url.toString(), '_blank');
}

/**
 * Generate a title from the first message
 * Truncates to 100 characters if needed
 * 
 * @param message - The first message in the conversation
 * @returns Truncated title
 */
export function generateSessionTitle(message: string): string {
  if (message.length <= 100) {
    return message;
  }
  return message.substring(0, 97) + '...';
}
