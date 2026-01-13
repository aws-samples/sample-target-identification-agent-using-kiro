# Design Document: Archive Session API Integration

## Overview

This design addresses the missing API Gateway endpoint for archiving research sessions. The archive Lambda function (`archive-session-function.py`) exists and contains complete logic for generating PDFs and uploading to S3, but it's not connected to the API Gateway. This causes the "Failed to archive after summary" error when users click the "Summarize & Complete" button.

The solution involves integrating the existing archive Lambda function into the CDK infrastructure by:
1. Adding the Lambda function to the AgentcoreMemory construct
2. Creating the POST `/memory/sessions/{sessionId}/archive` API endpoint
3. Configuring proper IAM permissions for S3, Memory, and CloudWatch
4. Ensuring CORS configuration matches existing endpoints

## Architecture

### Current State

```
Frontend (NewResearchPage.tsx)
    ↓ POST /memory/sessions/{sessionId}/archive
    ↓
API Gateway (memoryApi)
    ↓ [MISSING ENDPOINT] ❌
    ↓
archive-session-function.py (exists but not wired)
```

### Target State

```
Frontend (NewResearchPage.tsx)
    ↓ POST /memory/sessions/{sessionId}/archive
    ↓
API Gateway (memoryApi)
    ↓ [NEW ENDPOINT] ✅
    ↓ Lambda Integration
    ↓
ArchiveSessionFunction
    ├─ Read Memory Events (AgentCore Memory)
    ├─ Generate PDF (ReportLab)
    ├─ Upload to S3 (storageBucket/archived-sessions/)
    ├─ Delete Memory Events (AgentCore Memory)
    └─ Store Metadata (AgentCore Memory)
```

## Components and Interfaces

### 1. Archive Lambda Function (Existing)

**File:** `lib/stacks/backend/agentcore-memory/archive-session-function.py`

**Functionality:**
- Fetches all conversation events from AgentCore Memory
- Extracts messages and research name from events
- Generates PDF using ReportLab with formatted conversation
- Uploads PDF to S3 at `archived-sessions/{userId}/{sessionId}.pdf`
- Deletes all memory events for the session
- Creates final metadata events with PDF reference

**Environment Variables Required:**
- `AGENTCORE_MEMORY_ID` - Memory resource ID
- `AWS_REGION` - AWS region
- `ARCHIVE_BUCKET_NAME` - S3 bucket for archived PDFs

**IAM Permissions Required:**
- `bedrock-agentcore:ListEvents` - Read conversation history
- `bedrock-agentcore:DeleteEvent` - Delete archived events
- `bedrock-agentcore:CreateEvent` - Store metadata
- `s3:PutObject` - Upload PDF to S3
- `cloudwatch:PutMetricData` - Logging and metrics

### 2. CDK Infrastructure Changes

**File:** `lib/stacks/backend/agentcore-memory/index.ts`

**New Lambda Function:**
```typescript
public readonly archiveSessionFunction: CommonPythonFunction;
```

**Lambda Configuration:**
- Function name: `agentcore-memory-archive-session`
- Memory: 1024 MB (increased for PDF generation)
- Timeout: 120 seconds (increased for large conversations)
- Handler: `handler` in `archive-session-function.py`
- VPC: Same as other memory functions
- Environment: Memory ID + Archive Bucket Name

**New API Endpoint:**
```typescript
POST /memory/sessions/{sessionId}/archive
- Method: POST
- Authorization: Cognito User Pool
- Integration: Lambda (archiveSessionFunction)
- CORS: Same as existing endpoints
```

### 3. Storage Bucket Integration

The archive function needs access to the existing `storageBucket` from the Storage construct. This requires:

**In Backend Stack (`lib/stacks/backend/index.ts`):**
- Pass `storage.storageBucket` to AgentcoreMemory construct

**In AgentcoreMemory Construct:**
- Accept `storageBucket` as a prop
- Set `ARCHIVE_BUCKET_NAME` environment variable
- Grant `s3:PutObject` permission to archive Lambda

### 4. Frontend Integration (Existing)

**File:** `lib/stacks/frontend/app/src/services/memory-api.ts`

The `archiveSession` function already exists and correctly calls:
```typescript
POST /memory/sessions/{sessionId}/archive
```

**File:** `lib/stacks/frontend/app/src/pages/NewResearchPage.tsx`

The `handleSummarizeAndComplete` function already:
1. Generates summary via streaming
2. Waits 2 seconds after summary completes
3. Calls `archiveSession(sessionId)`
4. Updates session status to "completed"
5. Navigates to home page after 3 seconds

No frontend changes needed - the integration already exists.

## Data Models

### Archive Request

```typescript
// API Gateway Event
{
  requestContext: {
    authorizer: {
      claims: {
        sub: string  // Cognito user ID
      }
    }
  },
  pathParameters: {
    sessionId: string  // UUID
  }
}
```

### Archive Response (Success)

```typescript
{
  statusCode: 200,
  headers: {
    "Content-Type": "application/json",
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Allow-Headers": "Content-Type,Authorization",
    "Access-Control-Allow-Methods": "POST,OPTIONS"
  },
  body: {
    message: "Session archived successfully",
    sessionId: string,
    pdfKey: string,  // S3 key: archived-sessions/{userId}/{sessionId}.pdf
    pdfUrl: string   // s3://bucket/key
  }
}
```

### Archive Response (Error)

```typescript
{
  statusCode: 400 | 404 | 500,
  headers: {
    "Content-Type": "application/json",
    "Access-Control-Allow-Origin": "*"
  },
  body: {
    error: string,      // "Bad Request" | "Not Found" | "Internal Server Error"
    message: string     // Detailed error message
  }
}
```

### PDF Structure

```
Research Session PDF
├─ Title: Research Name or "Research Session"
├─ Metadata
│  ├─ Session ID
│  ├─ Archived Timestamp
│  └─ Total Messages
└─ Messages (chronological)
   ├─ User Message
   │  ├─ Label: "User • HH:MM:SS"
   │  └─ Content (formatted with markdown)
   └─ Assistant Message
      ├─ Label: "AI Research Assistant • HH:MM:SS"
      └─ Content (formatted with markdown)
```

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system-essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

### Property 1: Archive endpoint accessibility
*For any* authenticated user with a valid session ID, calling POST `/memory/sessions/{sessionId}/archive` should return either a success response (200) with PDF key or an error response (400/404/500) with error details
**Validates: Requirements 1.2, 1.3, 1.4**

### Property 2: PDF generation completeness
*For any* session with conversation messages, the generated PDF should contain all messages in chronological order with timestamps and role labels
**Validates: Requirements 1.5**

### Property 3: S3 upload consistency
*For any* successful archive operation, the PDF should be uploaded to S3 at the path `archived-sessions/{userId}/{sessionId}.pdf` and the response should contain this S3 key
**Validates: Requirements 1.3**

### Property 4: Memory cleanup
*For any* successful archive operation, all original memory events should be deleted and replaced with metadata events containing the PDF reference
**Validates: Requirements 1.1**

### Property 5: Authorization enforcement
*For any* archive request without valid Cognito authorization, the API Gateway should reject the request before invoking the Lambda function
**Validates: Requirements 2.2**

### Property 6: CORS header consistency
*For any* archive response, the CORS headers should match the allowed origins configured in the CDK stack
**Validates: Requirements 2.3**

### Property 7: Error logging
*For any* archive operation (success or failure), the Lambda function should log the operation details to CloudWatch
**Validates: Requirements 3.1, 3.4**

### Property 8: Error response format
*For any* archive failure, the response should include an appropriate HTTP status code and a JSON body with error details
**Validates: Requirements 3.2, 3.3**

## Error Handling

### Lambda Function Errors

1. **Session Not Found (404)**
   - Condition: No events found for session ID
   - Response: `{"error": "Not Found", "message": "Session not found or already archived"}`
   - Logging: Warning level

2. **No Messages (400)**
   - Condition: Events exist but no conversational messages found
   - Response: `{"error": "Bad Request", "message": "No conversation messages found in session"}`
   - Logging: Warning level

3. **Missing Parameters (400)**
   - Condition: Missing user ID or session ID from request
   - Response: `{"error": "Bad Request", "message": "Missing required field: {field}"}`
   - Logging: Error level

4. **PDF Generation Failure (500)**
   - Condition: ReportLab fails to generate PDF
   - Response: `{"error": "Internal Server Error", "message": "Failed to archive session"}`
   - Logging: Error level with stack trace

5. **S3 Upload Failure (500)**
   - Condition: S3 PutObject fails
   - Response: `{"error": "Internal Server Error", "message": "Failed to archive session"}`
   - Logging: Error level with stack trace

6. **Memory Deletion Failure (Partial)**
   - Condition: Some events fail to delete
   - Behavior: Log warnings but continue (non-critical)
   - Response: Success (200) - partial failure acceptable

### API Gateway Errors

1. **Unauthorized (401)**
   - Condition: Missing or invalid Cognito token
   - Handled by: API Gateway Cognito authorizer
   - Response: API Gateway standard 401 response

2. **Method Not Allowed (405)**
   - Condition: Non-POST request to archive endpoint
   - Handled by: API Gateway
   - Response: API Gateway standard 405 response

### Frontend Error Handling

The frontend already handles errors correctly:
```typescript
.catch((error) => {
    console.error("[NewResearchPage] Failed to archive after summary:", error);
    setHistoryError(
        error instanceof Error ? error.message : "Failed to archive session"
    );
})
```

## Testing Strategy

### Unit Tests

1. **Lambda Function Tests**
   - Test PDF generation with various message formats
   - Test S3 upload with mocked boto3 client
   - Test memory event deletion
   - Test error handling for missing sessions
   - Test error handling for empty conversations

2. **CDK Infrastructure Tests**
   - Verify archive Lambda is created with correct configuration
   - Verify API endpoint is created at correct path
   - Verify IAM permissions are granted
   - Verify CORS configuration matches other endpoints
   - Verify environment variables are set correctly

### Integration Tests

1. **End-to-End Archive Flow**
   - Create test session with messages
   - Call archive endpoint
   - Verify PDF exists in S3
   - Verify memory events are deleted
   - Verify metadata events are created

2. **Frontend Integration**
   - Test "Summarize & Complete" button flow
   - Verify summary generation
   - Verify archive call succeeds
   - Verify navigation to home page
   - Verify error display on failure

### Property-Based Tests

Property-based tests will be implemented using the Python `hypothesis` library for the Lambda function and TypeScript `fast-check` for the CDK infrastructure.

1. **Property 1: Archive endpoint accessibility**
   - Generate random valid session IDs and user IDs
   - Call archive endpoint
   - Verify response is either 200 with PDF key or error with details

2. **Property 2: PDF generation completeness**
   - Generate random conversation messages
   - Create PDF
   - Parse PDF and verify all messages are present

3. **Property 3: S3 upload consistency**
   - Generate random session data
   - Archive session
   - Verify S3 key matches expected pattern

## Implementation Notes

### CDK Changes Required

1. **Update AgentcoreMemoryProps interface:**
   ```typescript
   export interface AgentcoreMemoryProps {
       // ... existing props
       storageBucket: s3.IBucket;  // NEW
   }
   ```

2. **Add archive Lambda function:**
   ```typescript
   this.archiveSessionFunction = new CommonPythonFunction(this, "ArchiveSessionFunction", {
       entry: path.join(__dirname),
       index: "archive-session-function.py",
       handler: "handler",
       functionName: "agentcore-memory-archive-session",
       memorySize: 1024,  // Increased for PDF generation
       timeout: Duration.seconds(120),  // Increased for large conversations
       description: "Archive completed research session to PDF",
       environment: {
           ...lambdaEnvironment,
           ARCHIVE_BUCKET_NAME: props.storageBucket.bucketName,
       },
       ...lambdaVpcConfig,
   });
   ```

3. **Grant permissions:**
   ```typescript
   // Memory permissions
   this.grantReadPermissions(this.archiveSessionFunction);
   this.archiveSessionFunction.addToRolePolicy(
       new iam.PolicyStatement({
           effect: iam.Effect.ALLOW,
           actions: ["bedrock-agentcore:DeleteEvent", "bedrock-agentcore:CreateEvent"],
           resources: [this.memory.memoryArn],
       })
   );
   
   // S3 permissions
   props.storageBucket.grantPut(this.archiveSessionFunction, "archived-sessions/*");
   ```

4. **Add API endpoint:**
   ```typescript
   const archiveResource = sessionResource.addResource("archive");
   archiveResource.addMethod(
       "POST",
       new apigateway.LambdaIntegration(this.archiveSessionFunction),
       {
           authorizer: authorizer,
           authorizationType: apigateway.AuthorizationType.COGNITO,
       }
   );
   ```

5. **Update CORS configuration:**
   ```typescript
   defaultCorsPreflightOptions: {
       allowOrigins: props.allowedOrigins,
       allowMethods: ["GET", "POST", "DELETE", "OPTIONS"],  // Add POST
       allowHeaders: ["Content-Type", "Authorization"],
   }
   ```

6. **Update Backend stack:**
   ```typescript
   this.agentcoreMemory = new AgentcoreMemory(this, "agentcoreMemory", {
       userPool: auth.userPool,
       allowedOrigins: urls,
       webAclArn: auth.regionalWebAclArn,
       vpc: networking.vpc,
       securityGroup: networking.securityGroup,
       storageBucket: storage.storageBucket,  // NEW
   });
   ```

### Dependencies

The archive Lambda function requires these Python packages (already in requirements.txt):
- `boto3` - AWS SDK for S3 operations
- `bedrock-agentcore` - AgentCore Memory SDK
- `reportlab` - PDF generation library

### Deployment Considerations

1. **No Breaking Changes:** This is purely additive - no existing functionality is modified
2. **Backward Compatible:** Existing sessions continue to work
3. **Zero Downtime:** New endpoint can be deployed without affecting existing endpoints
4. **Rollback Safe:** If deployment fails, existing functionality remains intact

### Security Considerations

1. **Authentication:** Cognito User Pool authorizer ensures only authenticated users can archive
2. **Authorization:** User ID from Cognito token ensures users can only archive their own sessions
3. **S3 Access:** Archive Lambda has minimal S3 permissions (PutObject only to archived-sessions/ prefix)
4. **Memory Access:** Archive Lambda can only access memory events for the authenticated user
5. **CORS:** Restricted to configured allowed origins only

## Summary

This design integrates the existing archive Lambda function into the API Gateway by:
1. Adding the Lambda to the CDK construct with proper configuration
2. Creating the POST `/memory/sessions/{sessionId}/archive` endpoint
3. Granting necessary IAM permissions for S3, Memory, and CloudWatch
4. Ensuring CORS and authorization match existing patterns

The implementation is straightforward because:
- The Lambda function already exists and is complete
- The frontend integration already exists
- We're following established patterns from other memory endpoints
- No breaking changes or data migrations required

Once deployed, users will be able to successfully archive their research sessions to PDF when clicking "Summarize & Complete".
