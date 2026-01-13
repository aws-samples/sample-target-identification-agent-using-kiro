# Implementation Plan

- [x] 1. Implement query_faers function in database.py
  - Add query_faers function following the same pattern as query_pubmed, query_uspto
  - No separate client class needed - keep it simple like other database tools
  - Implement all search capabilities within the single function with intelligent routing
  - _Requirements: 2.1, 2.3_

- [x] 1.1 Implement core query_faers function
  - Write function with flexible optional parameters (prompt, drug_name, drug_names, adverse_event, date_range, severity_filter, age_group, limit, comparison_period, include_demographics, time_granularity, event_types)
  - Add OpenFDA FAERS API configuration (base URL)
  - Implement intelligent routing logic to determine operation type based on which parameters are provided
  - _Requirements: 2.1, 9.1, 1.1, 4.1, 5.1, 6.1, 7.1, 8.1, 10.1, 10.2, 10.3, 10.4_

- [ ]* 1.2 Write property test for FAERS tool routing
  - **Property 1: FAERS Tool Routing Correctness**
  - **Validates: Requirements 1.1, 9.1, 9.2**

- [ ]* 1.3 Write property test for error handling consistency
  - **Property 2: Response Format Consistency**
  - **Validates: Requirements 1.2, 2.4**

- [x] 1.4 Implement _search_adverse_events_by_drug helper function
  - Build OpenFDA search query for single drug adverse events
  - Add severity filter logic (all, serious, fatal)
  - Add age group filter logic (all, pediatric, adult, elderly)
  - Add date range filter logic
  - Execute OpenFDA API request
  - _Requirements: 4.1, 4.2, 17.1, 18.1, 19.1_

- [ ]* 1.5 Write property test for drug adverse event search
  - **Property 7: Drug Adverse Event Search**
  - **Validates: Requirements 4.1**

- [ ]* 1.6 Write property test for adverse event result completeness
  - **Property 8: Adverse Event Result Completeness**
  - **Validates: Requirements 4.2**

- [ ]* 1.7 Write property test for date range filtering
  - **Property 21: Date Range Filtering**
  - **Validates: Requirements 17.1**

- [ ]* 1.8 Write property test for severity filtering
  - **Property 22: Severity Filtering**
  - **Validates: Requirements 18.1**

- [ ]* 1.9 Write property test for age group filtering
  - **Property 23: Age Group Filtering**
  - **Validates: Requirements 19.1**

- [x] 1.10 Implement _get_drug_safety_profile helper function
  - Call _search_adverse_events_by_drug to get base data
  - Aggregate safety profile data (total reports, top events, severity distribution)
  - Analyze temporal trends
  - Include demographics if requested
  - _Requirements: 5.1, 5.2_

- [ ]* 1.11 Write property test for safety profile aggregation
  - **Property 9: Safety Profile Aggregation**
  - **Validates: Requirements 5.1**

- [ ]* 1.12 Write property test for safety profile completeness
  - **Property 10: Safety Profile Completeness**
  - **Validates: Requirements 5.2**

- [x] 1.13 Implement _search_patient_risk_factors helper function
  - Build OpenFDA search query for adverse event with optional drug filter
  - Add age group and severity filters
  - Execute OpenFDA API request with demographic counts
  - Analyze demographic patterns
  - _Requirements: 6.1_

- [ ]* 1.14 Write property test for patient risk factor analysis
  - **Property 11: Patient Risk Factor Analysis**
  - **Validates: Requirements 6.1**

- [x] 1.15 Implement _compare_drug_safety_profiles helper function
  - Validate drug_names list (2-5 drugs)
  - Get safety profile for each drug
  - Generate comparative analysis
  - Normalize data by reporting volume and time period
  - _Requirements: 7.1, 7.3_

- [ ]* 1.16 Write property test for comparative safety analysis
  - **Property 12: Comparative Safety Analysis**
  - **Validates: Requirements 7.1**

- [ ]* 1.17 Write property test for data normalization in comparisons
  - **Property 13: Data Normalization in Comparisons**
  - **Validates: Requirements 7.3**

- [x] 1.18 Implement _get_adverse_event_timeline helper function
  - Build OpenFDA search query for drug with optional event type filters
  - Determine count field based on time_granularity
  - Execute OpenFDA API request with count parameter
  - Format timeline results
  - _Requirements: 8.1_

- [ ]* 1.19 Write property test for adverse event timeline aggregation
  - **Property 14: Adverse Event Timeline Aggregation**
  - **Validates: Requirements 8.1**

- [x] 1.20 Implement intelligent routing logic in query_faers
  - Route to _compare_drug_safety_profiles when drug_names (2-5) provided
  - Route to _search_patient_risk_factors when adverse_event provided
  - Route to _get_adverse_event_timeline when time_granularity or event_types provided
  - Route to _get_drug_safety_profile when single drug_name with include_demographics=True
  - Route to _search_adverse_events_by_drug when single drug_name with include_demographics=False
  - _Requirements: 10.1, 10.2, 10.3, 10.4, 10.5_

- [ ]* 1.21 Write property test for intelligent routing - single drug
  - **Property 15: Intelligent Operation Routing - Single Drug**
  - **Validates: Requirements 10.1**

- [ ]* 1.22 Write property test for intelligent routing - multiple drugs
  - **Property 16: Intelligent Operation Routing - Multiple Drugs**
  - **Validates: Requirements 10.2**

- [ ]* 1.23 Write property test for intelligent routing - risk factors
  - **Property 17: Intelligent Operation Routing - Risk Factors**
  - **Validates: Requirements 10.3**

- [ ]* 1.24 Write property test for intelligent routing - timeline
  - **Property 18: Intelligent Operation Routing - Timeline**
  - **Validates: Requirements 10.4**

- [x] 1.25 Implement result formatting helper functions
  - Write _format_adverse_event_results helper
  - Write _format_risk_factor_results helper
  - Write _format_timeline_results helper
  - Write _generate_comparative_analysis helper
  - Include agent-friendly summaries and safety insights
  - _Requirements: 13.1, 20.1_

- [ ]* 1.26 Write property test for summary statistics presence
  - **Property 20: Summary Statistics Presence**
  - **Validates: Requirements 13.1**

- [ ]* 1.27 Write property test for metadata completeness
  - **Property 24: Metadata Completeness**
  - **Validates: Requirements 20.1**

- [x] 1.28 Implement error handling and retry logic
  - Handle OpenFDA API errors (404, 429, 500, etc.)
  - Implement exponential backoff for rate limits
  - Return structured error responses
  - _Requirements: 2.4, 12.2_

- [ ]* 1.29 Write property test for exponential backoff on rate limits
  - **Property 19: Exponential Backoff on Rate Limits**
  - **Validates: Requirements 12.2**

- [x] 2. Add query_faers to database module imports
  - Add query_faers to the imports in lambda_function.py
  - Ensure function is accessible for routing
  - _Requirements: 2.2_

- [ ]* 2.1 Write property test for error isolation
  - **Property 3: Error Isolation**
  - **Validates: Requirements 1.3**

- [ ]* 2.2 Write property test for multi-database session support
  - **Property 4: Multi-Database Session Support**
  - **Validates: Requirements 1.4**

- [x] 3. Update Lambda handler routing
  - Add FAERS tool routing to lambda_function.py
  - Map query_faers tool name to FAERS query function
  - Ensure proper parameter extraction and passing for all optional parameters
  - _Requirements: 9.1, 9.2, 9.3_

- [x] 3.1 Add query_faers routing case
  - Add single routing case for query_faers tool
  - Extract all optional parameters (prompt, drug_name, drug_names, adverse_event, date_range, severity_filter, age_group, limit, comparison_period, include_demographics, time_granularity, event_types)
  - Pass parameters to query_faers function
  - _Requirements: 9.1, 9.2_

- [x] 3.2 Update available tools list in error responses
  - Add query_faers to the available_tools list
  - Ensure error messages include FAERS tool
  - _Requirements: 9.4_

- [x] 4. Update tool schema
  - Add single FAERS tool definition to tool-schema.json
  - Ensure consistent parameter naming with other database tools
  - Include clear description with all search capabilities
  - _Requirements: 3.1, 3.2, 3.3, 3.4_

- [x] 4.1 Add query_faers tool definition
  - Define tool schema with all optional parameters
  - Write comprehensive description covering all operation types
  - Document parameter combinations and use cases
  - _Requirements: 3.1, 4.1, 5.1, 6.1, 7.1, 8.1_

- [ ]* 4.2 Write property test for parameter naming consistency
  - **Property 6: Parameter Naming Consistency**
  - **Validates: Requirements 3.3**

- [ ] 5. Update CDK infrastructure
  - Update Database Gateway CDK stack
  - Add FAERS environment variables
  - Update tool count in SSM parameter
  - _Requirements: 14.1, 14.2, 14.4_

- [ ] 5.1 Add FAERS environment variables to Lambda
  - Add OPENFDA_API_BASE_URL environment variable
  - Add REQUEST_TIMEOUT and MAX_RETRIES variables
  - No API key needed (OpenFDA is public API)
  - _Requirements: 14.2, 12.1_

- [ ] 5.2 Update SSM parameter with new tool count
  - Update tools_count from 36 to 37 (added 1 FAERS tool)
  - Update description to mention FDA FAERS adverse event data
  - _Requirements: 14.1_

- [ ] 5.3 Verify Lambda bundling
  - Verify no new dependencies are needed (FAERS uses existing requests library)
  - Confirm database.py with query_faers is included in deployment package
  - _Requirements: 14.1, 14.3_

- [ ] 6. Checkpoint - Ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.

- [ ] 7. Update documentation
  - Update README files to reflect unified gateway
  - Add migration notes to standalone FAERS tool
  - Document new FAERS tool in gateway documentation
  - **Note: Keep standalone FAERS implementation until manual testing confirms new integration works**
  - _Requirements: 16.4_

- [ ] 7.1 Add migration notice to standalone FAERS tool
  - Create README.md in fda-faers-search directory
  - Document that FAERS is being migrated to Database Gateway
  - Note that standalone version will remain until testing is complete
  - Provide instructions for using integrated query_faers tool
  - Include examples of different parameter combinations (adverse events, safety profile, risk factors, comparison, timeline)
  - _Requirements: 16.1_

- [ ] 7.2 Update Database Gateway documentation
  - Document query_faers tool in gateway README
  - Add examples of FAERS queries with different parameters
  - Update tool count and capabilities
  - Note that this is a new integration running alongside standalone version during testing
  - _Requirements: 16.4_

- [ ] 7.3 Testing and deprecation plan
  - After manual testing confirms new integration works correctly
  - Mark standalone FAERS Lambda for deprecation
  - Update agents to use Database Gateway for FAERS queries
  - Remove standalone FAERS infrastructure only after full verification
  - _Requirements: 16.1, 16.2, 16.3_

- [ ]* 8. Write property test for functionality preservation
  - **Property 5: Functionality Preservation**
  - **Validates: Requirements 2.1, 2.3**
  - Compare outputs from standalone and integrated versions with same inputs
