# Implementation Plan

- [ ] 1. Update AgentcoreMemory CDK construct to add archive Lambda function
  - Add `storageBucket` to AgentcoreMemoryProps interface
  - Create `archiveSessionFunction` using CommonPythonFunction
  - Set memory size to 1024 MB and timeout to 120 seconds
  - Configure environment variables: AGENTCORE_MEMORY_ID and ARCHIVE_BUCKET_NAME
  - _Requirements: 2.1, 2.4_

- [ ] 2. Configure IAM permissions for archive Lambda
  - Grant read permissions for AgentCore Memory (ListEvents, GetEvent)
  - Grant delete permissions for AgentCore Memory (DeleteEvent)
  - Grant create permissions for AgentCore Memory (CreateEvent)
  - Grant S3 PutObject permission for archived-sessions/* prefix
  - Grant CloudWatch PutMetricData permission
  - _Requirements: 2.4, 3.1_

- [ ] 3. Add archive API endpoint to API Gateway
  - Create POST /memory/sessions/{sessionId}/archive endpoint
  - Configure Cognito User Pool authorizer
  - Add Lambda integration for archiveSessionFunction
  - Update CORS configuration to include POST method
  - _Requirements: 2.1, 2.2, 2.3_

- [ ] 4. Update Backend stack to pass storage bucket
  - Modify AgentcoreMemory instantiation in lib/stacks/backend/index.ts
  - Pass storage.storageBucket as prop to AgentcoreMemory construct
  - _Requirements: 2.1_

- [ ] 5. Verify archive Lambda function dependencies
  - Confirm reportlab is in requirements.txt for PDF generation
  - Confirm boto3 is available for S3 operations
  - Confirm bedrock-agentcore is available for Memory operations
  - _Requirements: 1.5_

- [ ] 6. Add CDK Nag suppressions for archive Lambda
  - Add suppression for AwsSolutions-IAM4 (managed policies for VPC)
  - Add suppression for AwsSolutions-IAM5 (CloudWatch wildcard)
  - _Requirements: 2.4_

- [ ] 7. Deploy and test archive endpoint
  - Deploy CDK stack with new archive endpoint
  - Test archive endpoint with valid session
  - Verify PDF is generated and uploaded to S3
  - Verify memory events are deleted
  - Verify error handling for missing sessions
  - _Requirements: 1.1, 1.2, 1.3, 1.4, 1.5, 3.5_

- [ ] 8. Verify frontend integration
  - Test "Summarize & Complete" button in UI
  - Verify summary generation works
  - Verify archive call succeeds after summary
  - Verify navigation to home page after completion
  - Verify error message displays on failure
  - _Requirements: 4.1, 4.2, 4.3, 4.4, 4.5_
