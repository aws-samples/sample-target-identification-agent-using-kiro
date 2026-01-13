# Requirements Document

## Introduction

The USPTO Database Gateway Integration consolidates the standalone USPTO Patent Search Tool into the unified Database Gateway Lambda function. This integration enables pharmaceutical researchers to access patent data alongside 30+ other biomedical databases through a single, consistent interface. The unified gateway simplifies agent tool access, reduces infrastructure complexity, and provides a cohesive experience for multi-database research workflows in the target identification platform.

## Glossary

- **Database Gateway**: A unified Lambda function that provides access to multiple biomedical databases through a single AgentCore Gateway endpoint
- **USPTO Tool**: The existing standalone USPTO Patent Search Tool that provides access to the USPTO Open Data Portal API
- **Tool Schema**: JSON schema defining the input parameters and descriptions for each database query function
- **Lambda Handler**: The main entry point function that routes tool invocations to appropriate database query functions
- **AgentCore Gateway**: AWS Bedrock service that exposes Lambda functions as tools for AI agents

## Requirements

### Requirement 1

**User Story:** As a drug discovery scientist, I want to search USPTO patents through the same unified gateway as other biomedical databases, so that I can seamlessly integrate patent analysis into my research workflows.

#### Acceptance Criteria

1. WHEN a user invokes the query_uspto tool THEN the Database Gateway SHALL route the request to the USPTO query function
2. WHEN the USPTO query is successful THEN the system SHALL return patent data in the same structured format as other database tools
3. WHEN the USPTO API is unavailable THEN the system SHALL return appropriate error messages without affecting other database tools
4. WHEN multiple database queries are needed THEN the system SHALL allow USPTO queries alongside other database queries in the same session

### Requirement 2

**User Story:** As a platform developer, I want to migrate the USPTO Lambda function code into the Database Gateway, so that all database access logic is centralized in one location.

#### Acceptance Criteria

1. WHEN migrating USPTO code THEN the system SHALL preserve all existing USPTO search functionality
2. WHEN integrating into the gateway THEN the system SHALL add USPTO query functions to the database.py module
3. WHEN the migration is complete THEN the system SHALL maintain the same API interface for USPTO searches
4. WHEN handling USPTO requests THEN the system SHALL use the same error handling patterns as other database functions

### Requirement 3

**User Story:** As a system administrator, I want the USPTO tool schema integrated into the Database Gateway tool-schema.json, so that agents can discover and use USPTO tools through the unified gateway.

#### Acceptance Criteria

1. WHEN the tool schema is updated THEN it SHALL include all USPTO search tool definitions
2. WHEN agents query available tools THEN they SHALL see USPTO tools listed alongside other database tools
3. WHEN the schema defines USPTO tools THEN it SHALL use consistent parameter naming with other database tools
4. WHEN tool descriptions are provided THEN they SHALL clearly indicate USPTO-specific functionality

### Requirement 4

**User Story:** As a pharmaceutical researcher, I want to search patents by drug name through the unified gateway, so that I can identify relevant intellectual property for my target compounds.

#### Acceptance Criteria

1. WHEN a user provides a drug name THEN the system SHALL query USPTO for patents containing that drug name
2. WHEN patent results are returned THEN the system SHALL include patent numbers, titles, inventors, assignees, and filing dates
3. WHEN no patents are found THEN the system SHALL return an empty result set with appropriate messaging
4. WHEN the drug name is ambiguous THEN the system SHALL return all matching patents with relevance scores

### Requirement 5

**User Story:** As a competitive intelligence analyst, I want to search patents by assignee or inventor through the unified gateway, so that I can analyze competitor patent portfolios.

#### Acceptance Criteria

1. WHEN a user provides an assignee name THEN the system SHALL query USPTO for patents assigned to that entity
2. WHEN a user provides an inventor name THEN the system SHALL query USPTO for patents by that inventor
3. WHEN search results are returned THEN the system SHALL include patent metadata and technology classifications
4. WHEN multiple assignees or inventors match THEN the system SHALL return all matches with disambiguation information

### Requirement 6

**User Story:** As a patent analyst, I want to search patents by date range through the unified gateway, so that I can track recent patent activity in specific technology areas.

#### Acceptance Criteria

1. WHEN a user provides start and end dates THEN the system SHALL query USPTO for patents filed within that date range
2. WHEN date parameters are invalid THEN the system SHALL return validation errors with correct format examples
3. WHEN combining date filters with other search terms THEN the system SHALL apply all filters correctly
4. WHEN the date range is very large THEN the system SHALL implement appropriate result limits

### Requirement 7

**User Story:** As a platform developer, I want the Database Gateway Lambda handler to route USPTO tool invocations correctly, so that agents can seamlessly access USPTO functionality.

#### Acceptance Criteria

1. WHEN the Lambda handler receives a query_uspto tool invocation THEN it SHALL extract the tool name and parameters correctly
2. WHEN routing to USPTO functions THEN it SHALL map tool names to the appropriate query functions
3. WHEN USPTO functions execute THEN they SHALL return results in the standard gateway response format
4. WHEN errors occur THEN the handler SHALL return structured error responses with diagnostic information

### Requirement 8

**User Story:** As a system administrator, I want USPTO API credentials managed through the same configuration patterns as other database tools, so that credential management is consistent across the platform.

#### Acceptance Criteria

1. WHEN USPTO API keys are needed THEN the system SHALL retrieve them from environment variables or AWS Secrets Manager
2. WHEN API keys are missing THEN the system SHALL return clear error messages indicating configuration requirements
3. WHEN API keys are rotated THEN the system SHALL support hot-reloading without Lambda redeployment
4. WHEN multiple environments exist THEN each SHALL have separate USPTO API key configuration

### Requirement 9

**User Story:** As a drug discovery agent, I want USPTO search results to include agent-friendly summaries and insights, so that I can quickly understand patent landscape implications.

#### Acceptance Criteria

1. WHEN patent search results are returned THEN the system SHALL include summary statistics and key findings
2. WHEN multiple patents are found THEN the system SHALL provide insights about technology areas and top assignees
3. WHEN patent data includes classifications THEN the system SHALL interpret CPC codes into readable technology categories
4. WHEN generating recommendations THEN the system SHALL suggest next steps for patent analysis

### Requirement 10

**User Story:** As a platform developer, I want the Database Gateway CDK stack updated to include USPTO tool definitions, so that the infrastructure deployment includes USPTO integration.

#### Acceptance Criteria

1. WHEN the CDK stack is deployed THEN it SHALL include USPTO tools in the gateway tool schema
2. WHEN Lambda environment variables are configured THEN they SHALL include USPTO API configuration
3. WHEN IAM permissions are granted THEN they SHALL allow USPTO API access if needed
4. WHEN the gateway is created THEN it SHALL expose USPTO tools alongside other database tools

### Requirement 11

**User Story:** As a quality assurance engineer, I want comprehensive tests for USPTO integration, so that I can verify the integration works correctly.

#### Acceptance Criteria

1. WHEN unit tests are written THEN they SHALL cover all USPTO query functions in the database module
2. WHEN integration tests are written THEN they SHALL verify end-to-end USPTO queries through the Lambda handler
3. WHEN tests execute THEN they SHALL validate response formats match the gateway standard
4. WHEN error conditions are tested THEN they SHALL verify proper error handling and messaging

### Requirement 12

**User Story:** As a platform developer, I want to deprecate the standalone USPTO Lambda function, so that we eliminate duplicate infrastructure and reduce maintenance overhead.

#### Acceptance Criteria

1. WHEN the integration is complete THEN the standalone USPTO Lambda function SHALL be marked for deprecation
2. WHEN agents are updated THEN they SHALL use the unified Database Gateway for USPTO queries
3. WHEN the migration is verified THEN the standalone USPTO infrastructure SHALL be removed
4. WHEN documentation is updated THEN it SHALL reflect the new unified gateway approach
