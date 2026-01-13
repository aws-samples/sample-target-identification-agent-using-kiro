# Implementation Plan

- [x] 1. Implement query_pubmed function in database.py
  - Add query_pubmed function following the same pattern as query_uniprot, query_chembl, query_uspto
  - No separate client class needed - keep it simple like other database tools
  - Implement all search capabilities within the single function with intelligent routing
  - _Requirements: 2.1, 2.3_

- [x] 1.1 Implement core query_pubmed function
  - Write function with flexible optional parameters (prompt, topic, drug_name, biomarker, intervention, focus_areas, disease_context, condition, limit, years_back)
  - Add PubMed E-utilities API configuration (base URLs for esearch and efetch)
  - Implement intelligent routing logic to determine search type based on which parameters are provided
  - _Requirements: 2.1, 8.1, 1.1, 4.1, 5.1, 6.1, 7.1_

- [ ]* 1.2 Write property test for PubMed tool routing
  - **Property 1: PubMed Tool Routing Correctness**
  - **Validates: Requirements 1.1, 8.1, 8.2**

- [ ]* 1.3 Write property test for error handling consistency
  - **Property 6: Error Handling Consistency**
  - **Validates: Requirements 2.4**

- [x] 1.4 Implement PubMed query building logic
  - Build appropriate PubMed query based on search type (topic, drug, biomarker, clinical trial)
  - Add focus_areas filtering for drug searches
  - Add disease_context filtering for biomarker searches
  - Add condition filtering for clinical trial searches
  - Add publication type filters for clinical trial searches (RCT, meta-analysis, systematic review)
  - _Requirements: 4.1, 5.1, 5.2, 6.1, 6.2, 7.1, 7.3_

- [ ]* 1.5 Write property test for topic search functionality
  - **Property 8: Topic Search Functionality**
  - **Validates: Requirements 4.1**

- [ ]* 1.6 Write property test for drug search functionality
  - **Property 11: Drug Search Functionality**
  - **Validates: Requirements 5.1**

- [ ]* 1.7 Write property test for focus area filtering
  - **Property 12: Focus Area Filtering**
  - **Validates: Requirements 5.2**

- [ ]* 1.8 Write property test for biomarker search functionality
  - **Property 13: Biomarker Search Functionality**
  - **Validates: Requirements 6.1**

- [ ]* 1.9 Write property test for disease context filtering
  - **Property 14: Disease Context Filtering**
  - **Validates: Requirements 6.2**

- [ ]* 1.10 Write property test for clinical trial search functionality
  - **Property 15: Clinical Trial Search Functionality**
  - **Validates: Requirements 7.1**

- [ ]* 1.11 Write property test for publication type prioritization
  - **Property 16: Publication Type Prioritization**
  - **Validates: Requirements 7.3**

- [x] 1.12 Implement date range filtering
  - Build date filter based on years_back parameter
  - Apply date filter to all search queries
  - Use sensible defaults based on search type
  - _Requirements: 14.1, 14.3_

- [ ]* 1.13 Write property test for date range filtering
  - **Property 20: Date Range Filtering**
  - **Validates: Requirements 14.1**

- [x] 1.14 Implement PubMed API request execution
  - Execute esearch request to get PMIDs
  - Execute efetch request to get article details
  - Handle API errors and rate limiting (0.34s delay between requests)
  - Implement exponential backoff and retry logic
  - _Requirements: 2.1, 2.4, 9.1_

- [ ]* 1.15 Write property test for result limit enforcement
  - **Property 21: Result Limit Enforcement**
  - **Validates: Requirements 4.2, 5.1, 6.1, 7.1**

- [x] 1.16 Implement article parsing helper function
  - Write _parse_pubmed_articles helper function
  - Parse XML response from PubMed efetch
  - Extract PMID, title, abstract, authors, journal, publication year, keywords
  - Generate PubMed URLs for each article
  - _Requirements: 4.2, 15.1, 15.2_

- [ ]* 1.17 Write property test for article result completeness
  - **Property 9: Article Result Completeness**
  - **Validates: Requirements 4.2, 15.1, 15.2**

- [x] 1.18 Implement relevance scoring
  - Write _calculate_relevance_score helper function
  - Calculate scores based on search term presence in title, abstract, keywords
  - Sort results by relevance score in descending order
  - _Requirements: 4.4, 10.3_

- [ ]* 1.19 Write property test for relevance sorting
  - **Property 10: Relevance Sorting**
  - **Validates: Requirements 4.4**

- [ ]* 1.20 Write property test for relevance score calculation
  - **Property 19: Relevance Score Calculation**
  - **Validates: Requirements 10.3**

- [x] 1.21 Implement research type classification
  - Write _classify_research_type helper function
  - Classify articles as Clinical Trial, Meta-Analysis/Review, In Vitro Study, Animal Study, or Basic Research
  - Include classification in agent_summary for each article
  - _Requirements: 10.2_

- [x] 1.22 Implement publication recency assessment
  - Write _assess_recency helper function
  - Classify publications as Very Recent, Recent, Moderately Recent, or Older
  - Include recency in agent_summary for each article
  - _Requirements: 10.2_

- [x] 1.23 Implement literature summary generation
  - Write _generate_literature_summary helper function
  - Generate summary statistics (total_articles, search_term, research_trends, recent_articles)
  - Count articles by research type
  - Count recent articles
  - _Requirements: 10.1, 10.2_

- [ ]* 1.24 Write property test for summary statistics presence
  - **Property 17: Summary Statistics Presence**
  - **Validates: Requirements 10.1**

- [ ]* 1.25 Write property test for research trends analysis
  - **Property 18: Research Trends Analysis**
  - **Validates: Requirements 10.2**

- [x] 2. Add query_pubmed to database module imports
  - Add query_pubmed to the imports in lambda_function.py
  - Ensure function is accessible for routing
  - _Requirements: 2.2_

- [ ]* 2.1 Write property test for response format consistency
  - **Property 2: Response Format Consistency**
  - **Validates: Requirements 1.2, 8.3**

- [x] 3. Update Lambda handler routing
  - Add PubMed tool routing to lambda_function.py
  - Map query_pubmed tool name to PubMed query function
  - Ensure proper parameter extraction and passing for all optional parameters
  - _Requirements: 7.1, 7.2, 8.1, 8.2, 8.3_

- [x] 3.1 Add query_pubmed routing case
  - Add single routing case for query_pubmed tool
  - Extract all optional parameters (prompt, topic, drug_name, biomarker, intervention, focus_areas, disease_context, condition, limit, years_back)
  - Pass parameters to query_pubmed function
  - _Requirements: 7.1, 7.2, 8.1, 8.2_

- [x] 3.2 Update available tools list in error responses
  - Add query_pubmed to the available_tools list
  - Ensure error messages include PubMed tool
  - _Requirements: 7.4_

- [ ]* 3.3 Write property test for error isolation
  - **Property 3: Error Isolation**
  - **Validates: Requirements 1.3**

- [ ]* 3.4 Write property test for multi-database session support
  - **Property 4: Multi-Database Session Support**
  - **Validates: Requirements 1.4**

- [x] 4. Update tool schema
  - Add single PubMed tool definition to tool-schema.json
  - Ensure consistent parameter naming with other database tools
  - Include clear description with all search capabilities
  - _Requirements: 3.1, 3.2, 3.3_

- [x] 4.1 Add query_pubmed tool definition
  - Define tool schema with all optional parameters (prompt, topic, drug_name, biomarker, intervention, focus_areas, disease_context, condition, limit, years_back)
  - Write comprehensive description covering all search types
  - Document parameter combinations and use cases
  - _Requirements: 3.1, 4.1, 5.1, 6.1, 7.1_

- [ ]* 4.2 Write property test for parameter naming consistency
  - **Property 7: Parameter Naming Consistency**
  - **Validates: Requirements 3.3**

- [x] 5. Update CDK infrastructure
  - Update Database Gateway CDK stack
  - Add PubMed environment variables
  - Update tool count in SSM parameter
  - _Requirements: 10.1, 10.2, 11.1_

- [x] 5.1 Add PubMed environment variables to Lambda
  - Add PUBMED_API_BASE_URL environment variable
  - Add REQUEST_TIMEOUT and MAX_RETRIES variables
  - No API key needed (PubMed is public API)
  - _Requirements: 10.2, 9.1_

- [x] 5.2 Update SSM parameter with new tool count
  - Update tools_count from 35 to 36 (added 1 PubMed tool)
  - Update description to mention PubMed literature search
  - _Requirements: 10.1_

- [x] 5.3 Verify Lambda bundling
  - Verify no new dependencies are needed (PubMed uses existing requests library and xml.etree from stdlib)
  - Confirm database.py with query_pubmed is included in deployment package
  - _Requirements: 10.1, 11.1_

- [ ] 6. Checkpoint - Ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.

- [x] 7. Update documentation
  - Update README files to reflect unified gateway
  - Add migration notes to standalone PubMed tool
  - Document new PubMed tool in gateway documentation
  - **Note: Keep standalone PubMed implementation until manual testing confirms new integration works**
  - _Requirements: 12.4, 13.4_

- [x] 7.1 Add migration notice to standalone PubMed tool
  - Create README.md in pubmed-search directory
  - Document that PubMed is being migrated to Database Gateway
  - Note that standalone version will remain until testing is complete
  - Provide instructions for using integrated query_pubmed tool
  - Include examples of different parameter combinations (topic, drug, biomarker, clinical trial searches)
  - _Requirements: 13.1_

- [x] 7.2 Update Database Gateway documentation
  - Document query_pubmed tool in gateway README
  - Add examples of PubMed queries with different parameters (topic search, drug search with focus areas, biomarker search with disease context, clinical trial search with condition)
  - Update tool count and capabilities
  - Note that this is a new integration running alongside standalone version during testing
  - _Requirements: 13.4_

- [ ] 7.3 Testing and deprecation plan
  - After manual testing confirms new integration works correctly
  - Mark standalone PubMed Lambda for deprecation
  - Update agents to use Database Gateway for PubMed queries
  - Remove standalone PubMed infrastructure only after full verification
  - _Requirements: 13.1, 13.2, 13.3_

- [ ]* 8. Write property test for functionality preservation
  - **Property 5: Functionality Preservation**
  - **Validates: Requirements 2.1, 2.3**
  - Compare outputs from standalone and integrated versions with same inputs
