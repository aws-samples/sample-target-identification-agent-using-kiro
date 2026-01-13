# Requirements Document

## Introduction

The Target Identification Platform's chat interface includes a "Summarize & Complete" feature that generates a conversation summary and archives the session to PDF. Currently, this feature fails with a "Failed to archive after summary" network error because the archive API endpoint is not properly configured in the API Gateway, even though the Lambda function exists.

## Glossary

- **AgentCore Memory**: AWS Bedrock AgentCore service for storing conversation history
- **Archive Endpoint**: API Gateway endpoint for archiving completed research sessions to PDF
- **Memory API**: REST API Gateway providing access to AgentCore Memory operations
- **Session**: A research conversation with unique session ID
- **Lambda Function**: AWS Lambda serverless function handling archive logic
- **API Gateway**: AWS service managing REST API endpoints
- **CDK Stack**: AWS Cloud Development Kit infrastructure-as-code definition

## Requirements

### Requirement 1

**User Story:** As a researcher, I want to archive my completed research sessions to PDF, so that I can preserve my work and free up memory storage.

#### Acceptance Criteria

1. WHEN a user clicks "Summarize & Complete" THEN the system SHALL generate a conversation summary and archive the session to PDF
2. WHEN the archive request is sent THEN the API Gateway SHALL route the request to the archive Lambda function
3. WHEN the archive completes successfully THEN the system SHALL return the PDF S3 key to the frontend
4. WHEN the archive fails THEN the system SHALL return a clear error message to the user
5. WHEN the PDF is generated THEN the system SHALL include all conversation messages with timestamps and formatting

### Requirement 2

**User Story:** As a developer, I want the archive API endpoint properly configured in the CDK infrastructure, so that the frontend can successfully call the archive functionality.

#### Acceptance Criteria

1. WHEN the CDK stack is deployed THEN the API Gateway SHALL include a POST endpoint at `/memory/sessions/{sessionId}/archive`
2. WHEN the archive endpoint is called THEN the API Gateway SHALL use Cognito authorization
3. WHEN the archive endpoint is configured THEN the system SHALL include proper CORS headers for allowed origins
4. WHEN the archive Lambda is invoked THEN the system SHALL have permissions to read memory events, generate PDFs, upload to S3, and delete events
5. WHEN the archive endpoint is added THEN the system SHALL maintain consistency with existing memory API patterns

### Requirement 3

**User Story:** As a system administrator, I want proper error handling and logging for the archive functionality, so that I can troubleshoot issues and monitor system health.

#### Acceptance Criteria

1. WHEN the archive Lambda executes THEN the system SHALL log all operations to CloudWatch
2. WHEN an error occurs during archiving THEN the system SHALL return appropriate HTTP status codes (400, 404, 500)
3. WHEN the archive fails THEN the system SHALL include error details in the response body
4. WHEN the archive succeeds THEN the system SHALL log the S3 key and session ID
5. WHEN the archive endpoint is called THEN the system SHALL validate the session exists before processing

### Requirement 4

**User Story:** As a researcher, I want the frontend to handle archive responses gracefully, so that I understand what happened with my archive request.

#### Acceptance Criteria

1. WHEN the archive succeeds THEN the frontend SHALL display the summary and navigate to the home page
2. WHEN the archive fails THEN the frontend SHALL display a clear error message
3. WHEN the archive is in progress THEN the frontend SHALL show a loading indicator
4. WHEN the summary is generated THEN the frontend SHALL wait for user to read before archiving
5. WHEN the archive completes THEN the frontend SHALL update the session status to "completed"
