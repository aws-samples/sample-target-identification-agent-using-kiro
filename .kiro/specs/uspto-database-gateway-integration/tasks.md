# Implementation Plan

- [x] 1. Implement query_uspto function in database.py
  - Add query_uspto function following the same pattern as query_uniprot, query_chembl
  - No separate client class needed - keep it simple like other database tools
  - Implement all search capabilities within the single function
  - _Requirements: 2.1, 2.3_

- [x] 1.1 Implement core query_uspto function
  - Write function with flexible optional parameters (prompt, search_query, drug_name, inventor_name, assignee_name, start_date, end_date, filing_days_in_past, limit)
  - Add USPTO API configuration (base URL, API key from environment)
  - Implement parameter-based query building logic
  - _Requirements: 2.1, 8.1, 1.1, 4.1, 5.1, 5.2, 6.1_

- [ ]* 1.2 Write property test for error handling
  - **Property 6: Error Handling Consistency**
  - **Validates: Requirements 2.4, 7.4**

- [x] 1.3 Implement USPTO API request execution
  - Build USPTO API payload based on parameters
  - Execute POST request with proper headers and timeout
  - Handle API errors and rate limiting
  - _Requirements: 2.1, 2.4_

- [ ]* 1.4 Write property test for drug search
  - **Property 8: Drug Search Completeness**
  - **Validates: Requirements 4.1, 4.2**

- [ ]* 1.5 Write property test for inventor search
  - **Property 11: Inventor Search Accuracy**
  - **Validates: Requirements 5.2**

- [ ]* 1.6 Write property test for assignee search
  - **Property 10: Assignee Search Accuracy**
  - **Validates: Requirements 5.1**

- [ ]* 1.7 Write property test for date range search
  - **Property 13: Date Range Filtering**
  - **Validates: Requirements 6.1, 6.3**

- [ ]* 1.8 Write property test for date validation
  - **Property 14: Date Validation**
  - **Validates: Requirements 6.2**

- [x] 1.9 Implement result formatting helper function
  - Write _format_uspto_results helper function
  - Process patent records into agent-friendly structure
  - Include relevance scoring, summaries, insights, and recommendations
  - _Requirements: 9.1, 9.2, 9.3, 9.4_

- [ ]* 1.10 Write property test for relevance scoring
  - **Property 9: Relevance Scoring**
  - **Validates: Requirements 4.4**

- [ ]* 1.11 Write property test for summary presence
  - **Property 16: Summary Presence**
  - **Validates: Requirements 9.1**

- [ ]* 1.12 Write property test for insights generation
  - **Property 17: Insights Generation**
  - **Validates: Requirements 9.2**

- [ ]* 1.13 Write property test for CPC code interpretation
  - **Property 18: CPC Code Interpretation**
  - **Validates: Requirements 9.3**

- [ ]* 1.14 Write property test for recommendations presence
  - **Property 19: Recommendations Presence**
  - **Validates: Requirements 9.4**

- [x] 2. Add query_uspto to database module imports
  - Add query_uspto to the imports in lambda_function.py
  - Ensure function is accessible for routing
  - _Requirements: 2.2_

- [ ]* 2.1 Write property test for response format consistency
  - **Property 2: Response Format Consistency**
  - **Validates: Requirements 1.2, 7.3**

- [ ]* 2.2 Write property test for metadata completeness
  - **Property 12: Metadata Completeness**
  - **Validates: Requirements 5.3**

- [x] 3. Update Lambda handler routing
  - Add USPTO tool routing to lambda_function.py
  - Map query_uspto tool name to USPTO query function
  - Ensure proper parameter extraction and passing for all optional parameters
  - _Requirements: 7.1, 7.2_

- [x] 3.1 Add query_uspto routing case
  - Add single routing case for query_uspto tool
  - Extract all optional parameters (search_query, drug_name, inventor_name, assignee_name, start_date, end_date, filing_days_in_past, limit)
  - Pass parameters to query_uspto function
  - _Requirements: 7.1, 7.2_

- [ ]* 3.2 Write property test for USPTO tool routing
  - **Property 1: USPTO Tool Routing Correctness**
  - **Validates: Requirements 1.1, 7.1, 7.2**

- [x] 3.3 Update available tools list in error responses
  - Add query_uspto to the available_tools list
  - Ensure error messages include USPTO tool
  - _Requirements: 7.4_

- [ ]* 3.4 Write property test for error isolation
  - **Property 3: Error Isolation**
  - **Validates: Requirements 1.3**

- [ ]* 3.5 Write property test for multi-database session support
  - **Property 4: Multi-Database Session Support**
  - **Validates: Requirements 1.4**

- [x] 4. Update tool schema
  - Add single USPTO tool definition to tool-schema.json
  - Ensure consistent parameter naming with other database tools
  - Include clear description with all search capabilities
  - _Requirements: 3.1, 3.2, 3.3_

- [x] 4.1 Add query_uspto tool definition
  - Define tool schema with all optional parameters (search_query, drug_name, inventor_name, assignee_name, start_date, end_date, filing_days_in_past, limit)
  - Write comprehensive description covering all search types
  - Document parameter combinations and use cases
  - _Requirements: 3.1, 4.1, 5.1, 5.2, 6.1_

- [ ]* 4.2 Write property test for parameter naming consistency
  - **Property 7: Parameter Naming Consistency**
  - **Validates: Requirements 3.3**

- [-] 5. Update CDK infrastructure
  - Update Database Gateway CDK stack
  - Add USPTO environment variables
  - Update tool count in SSM parameter
  - ⚠️ **SECURITY**: Remove hardcoded USPTO API key from database.py before production deployment
  - _Requirements: 10.1, 10.2, 8.1_

- [x] 5.1 Add USPTO environment variables to Lambda
  - Add USPTO_API_BASE_URL environment variable
  - Add USPTO_API_KEY environment variable (from Secrets Manager or env)
  - Add REQUEST_TIMEOUT and MAX_RETRIES variables
  - _Requirements: 10.2, 8.1_

- [x] 5.2 Update SSM parameter with new tool count
  - Update tools_count from 34 to 35 (added 1 USPTO tool)
  - Update description to mention USPTO patents
  - _Requirements: 10.1_

- [x] 5.3 Verify Lambda bundling
  - Verify no new dependencies are needed (USPTO uses existing requests library)
  - Confirm database.py with query_uspto is included in deployment package
  - _Requirements: 10.1_

- [ ] 5.4 ⚠️ **SECURITY: Remove hardcoded API key before production**
  - Remove hardcoded USPTO_API_KEY fallback from CDK stack (lib/stacks/backend/agentcore-database-gateway/index.ts line 120)
  - Configure USPTO_API_KEY via AWS Secrets Manager or environment variables
  - Update CDK stack to inject API key from Secrets Manager
  - Verify API key is not logged or exposed in error messages
  - Test that Lambda fails gracefully when API key is missing
  - _Requirements: 8.1, 8.2, 8.3_
  - **Status: CRITICAL - Hardcoded key currently present in CDK stack as fallback**
  - **Location**: `lib/stacks/backend/agentcore-database-gateway/index.ts:120`
  - **Current Value**: `process.env.USPTO_API_KEY || "naodxkbhcbsmypujpqjszfkowkpsbl"`
  - **Required Action**: Remove fallback value and implement proper secret management

- [x] 6. Update documentation
  - Update README files to reflect unified gateway
  - Add migration notes to standalone USPTO tool
  - Document new USPTO tool in gateway documentation
  - **Note: Keep standalone USPTO implementation until manual testing confirms new integration works**
  - _Requirements: 12.4_
  - **Status: COMPLETED - Database Gateway README updated with comprehensive USPTO documentation**

- [x] 6.1 Add migration notice to standalone USPTO tool
  - Create README.md in uspto-patent-search directory
  - Document that USPTO is being migrated to Database Gateway
  - Note that standalone version will remain until testing is complete
  - Provide instructions for using integrated query_uspto tool
  - Include examples of different parameter combinations
  - _Requirements: 12.1_
  - **Status: COMPLETED**

- [x] 6.2 Update Database Gateway documentation
  - Document query_uspto tool in gateway README
  - Add examples of USPTO queries with different parameters (drug search, inventor search, date range, etc.)
  - Update tool count and capabilities
  - Note that this is a new integration running alongside standalone version during testing
  - _Requirements: 12.4_
  - **Status: COMPLETED - Added comprehensive USPTO section with parameters, examples, and response format**

- [x] 6.3 Testing and deprecation plan
  - After manual testing confirms new integration works correctly
  - Mark standalone USPTO Lambda for deprecation
  - Update agents to use Database Gateway for USPTO queries
  - Remove standalone USPTO infrastructure only after full verification
  - _Requirements: 12.1, 12.2, 12.3_
