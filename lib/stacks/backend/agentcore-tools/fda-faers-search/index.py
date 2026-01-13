"""
FDA FAERS Search Tool for Amazon Bedrock AgentCore Gateway

This Lambda function provides comprehensive access to FDA Adverse Event Reporting System (FAERS) data
through Amazon Athena queries. It supports multiple search capabilities for pharmaceutical research
and drug safety assessment.

The function handles tool invocations from agents and returns structured responses
that agents can use for drug safety assessment and adverse event analysis workflows.
"""

import json
import logging
import os
import time
from datetime import datetime
from typing import Any, Dict, List, Optional
import boto3
from botocore.exceptions import ClientError

# Configure logging with best practices
logger = logging.getLogger()
log_level = os.environ.get("LOG_LEVEL", "INFO").upper()
logger.setLevel(getattr(logging, log_level, logging.INFO))

# Add structured logging format
if not logger.handlers:
    handler = logging.StreamHandler()
    formatter = logging.Formatter(
        "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )
    handler.setFormatter(formatter)
    logger.addHandler(handler)

# Initialize AWS clients with error handling
try:
    athena_client = boto3.client("athena")
    s3_client = boto3.client("s3")
    glue_client = boto3.client("glue")
    logger.info("AWS clients initialized successfully")
except Exception as e:
    logger.error(f"Failed to initialize AWS clients: {str(e)}")
    raise

# Environment variables with validation
FAERS_DATABASE_NAME = os.getenv("FAERS_DATABASE_NAME", "faers_database")
FAERS_DATA_BUCKET = os.getenv("FAERS_DATA_BUCKET")
ATHENA_WORKGROUP = os.getenv("ATHENA_WORKGROUP", "faers-queries")
ATHENA_OUTPUT_LOCATION = os.getenv("ATHENA_OUTPUT_LOCATION")

# Configuration constants
REQUEST_TIMEOUT = int(
    os.environ.get("REQUEST_TIMEOUT", "300")
)  # 5 minutes for Athena queries
MAX_RETRIES = int(os.environ.get("MAX_RETRIES", "3"))
DEFAULT_LIMIT = 50
MAX_LIMIT = 200

# Validate required environment variables
if not FAERS_DATA_BUCKET:
    logger.error("FAERS_DATA_BUCKET environment variable is required")
    raise ValueError("FAERS_DATA_BUCKET environment variable is required")

if not ATHENA_OUTPUT_LOCATION:
    logger.error("ATHENA_OUTPUT_LOCATION environment variable is required")
    raise ValueError("ATHENA_OUTPUT_LOCATION environment variable is required")


class FAERSSearchTool:
    """Main FAERS search tool class for AgentCore Gateway integration"""

    def __init__(self):
        self.athena_client = athena_client
        self.s3_client = s3_client
        self.glue_client = glue_client
        self.database = FAERS_DATABASE_NAME
        self.workgroup = ATHENA_WORKGROUP
        self.output_location = ATHENA_OUTPUT_LOCATION

        # Initialize health check status
        self._health_status = {"initialized": False, "last_check": None}

        # Perform initialization health check
        self._initialize_and_health_check()

        logger.info("FAERSSearchTool initialized successfully")

    def _initialize_and_health_check(self):
        """Perform initialization and basic health checks"""
        try:
            # Check Athena workgroup exists
            try:
                self.athena_client.get_work_group(WorkGroup=self.workgroup)
                logger.info(f"Athena workgroup '{self.workgroup}' is accessible")
            except ClientError as e:
                if e.response["Error"]["Code"] == "InvalidRequestException":
                    logger.warning(
                        f"Athena workgroup '{self.workgroup}' not found - may need to be created"
                    )
                else:
                    raise

            # Check Glue database exists
            try:
                self.glue_client.get_database(Name=self.database)
                logger.info(f"Glue database '{self.database}' is accessible")
            except ClientError as e:
                if e.response["Error"]["Code"] == "EntityNotFoundException":
                    logger.warning(
                        f"Glue database '{self.database}' not found - may need to be created"
                    )
                else:
                    raise

            # Check S3 buckets are accessible
            try:
                self.s3_client.head_bucket(Bucket=FAERS_DATA_BUCKET)
                logger.info(f"S3 data bucket '{FAERS_DATA_BUCKET}' is accessible")
            except ClientError as e:
                logger.warning(
                    f"S3 data bucket '{FAERS_DATA_BUCKET}' access issue: {str(e)}"
                )

            # Check output location bucket
            output_bucket = ATHENA_OUTPUT_LOCATION.replace("s3://", "").split("/")[0]
            try:
                self.s3_client.head_bucket(Bucket=output_bucket)
                logger.info(f"S3 output bucket '{output_bucket}' is accessible")
            except ClientError as e:
                logger.warning(
                    f"S3 output bucket '{output_bucket}' access issue: {str(e)}"
                )

            self._health_status = {
                "initialized": True,
                "last_check": datetime.utcnow().isoformat(),
                "status": "healthy",
            }

        except Exception as e:
            logger.error(f"Health check failed during initialization: {str(e)}")
            self._health_status = {
                "initialized": False,
                "last_check": datetime.utcnow().isoformat(),
                "status": "unhealthy",
                "error": str(e),
            }
            # Don't raise exception - allow tool to function with degraded capabilities

    def health_check(self) -> Dict[str, Any]:
        """Perform health check and return status"""
        try:
            # Update health check timestamp
            self._health_status["last_check"] = datetime.utcnow().isoformat()

            # Basic connectivity test
            self.athena_client.list_work_groups(MaxResults=1)

            self._health_status["status"] = "healthy"

            return {
                "success": True,
                "tool_name": "health_check",
                "health_status": self._health_status,
                "environment": {
                    "database": self.database,
                    "workgroup": self.workgroup,
                    "data_bucket": FAERS_DATA_BUCKET,
                    "output_location": self.output_location,
                },
                "timestamp": datetime.utcnow().isoformat(),
            }

        except Exception as e:
            logger.error(f"Health check failed: {str(e)}")
            self._health_status["status"] = "unhealthy"
            self._health_status["error"] = str(e)

            return {
                "success": False,
                "tool_name": "health_check",
                "health_status": self._health_status,
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat(),
            }

    def search_adverse_events_by_drug(self, drug_name: str, **kwargs) -> Dict[str, Any]:
        """
        Search for adverse events associated with a specific drug

        Args:
            drug_name: Name of the drug to search for
            **kwargs: Additional filters (date_range, severity_filter, age_group, limit)

        Returns:
            Dict containing search results and agent-friendly summary
        """
        try:
            logger.info(f"Searching adverse events for drug: {drug_name}")

            # Build and execute query
            query = self._build_adverse_events_query(drug_name, kwargs)
            results = self._execute_athena_query(query)

            # Process results for agent consumption
            processed_results = self._process_adverse_events_results(results, drug_name)

            return {
                "success": True,
                "tool_name": "search_adverse_events_by_drug",
                "query_parameters": {"drug_name": drug_name, **kwargs},
                "total_results": len(results),
                "results": processed_results["events"],
                "agent_summary": processed_results["summary"],
                "insights": processed_results["insights"],
                "recommendations": processed_results["recommendations"],
                "timestamp": time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime()),
            }

        except Exception as e:
            logger.error(f"Error searching adverse events: {str(e)}")
            return self._create_error_response("search_adverse_events_by_drug", str(e))

    def get_drug_safety_profile(self, drug_name: str, **kwargs) -> Dict[str, Any]:
        """
        Get comprehensive safety profile analysis for a drug

        Args:
            drug_name: Name of the drug to analyze
            **kwargs: Additional parameters (comparison_period, include_demographics)

        Returns:
            Dict containing comprehensive safety profile analysis
        """
        try:
            logger.info(
                f"Generating comprehensive safety profile for drug: {drug_name}"
            )

            # Extract parameters
            comparison_period = kwargs.get("comparison_period", "all")
            include_demographics = kwargs.get("include_demographics", True)

            # Execute multiple queries for comprehensive analysis
            safety_profile = self._build_comprehensive_safety_profile(
                drug_name, comparison_period, include_demographics
            )

            return {
                "success": True,
                "tool_name": "get_drug_safety_profile",
                "query_parameters": {"drug_name": drug_name, **kwargs},
                "drug_name": drug_name,
                "safety_profile": safety_profile,
                "agent_summary": safety_profile["summary"],
                "insights": safety_profile["insights"],
                "recommendations": safety_profile["recommendations"],
                "timestamp": time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime()),
            }

        except Exception as e:
            logger.error(f"Error generating safety profile: {str(e)}")
            return self._create_error_response("get_drug_safety_profile", str(e))

    def search_patient_risk_factors(
        self, filters: Dict[str, Any], **kwargs
    ) -> Dict[str, Any]:
        """
        Analyze patient populations at risk for adverse events

        Args:
            filters: Dictionary of search filters
            **kwargs: Additional parameters

        Returns:
            Dict containing patient risk analysis
        """
        try:
            logger.info("Analyzing patient risk factors")

            # Placeholder implementation - will be implemented in later tasks
            return {
                "success": True,
                "tool_name": "search_patient_risk_factors",
                "query_parameters": {"filters": filters, **kwargs},
                "message": "Patient risk factor analysis - implementation pending in task 6",
                "timestamp": time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime()),
            }

        except Exception as e:
            logger.error(f"Error analyzing patient risk factors: {str(e)}")
            return self._create_error_response("search_patient_risk_factors", str(e))

    def compare_drug_safety_profiles(
        self, drug_names: List[str], **kwargs
    ) -> Dict[str, Any]:
        """
        Compare safety profiles between multiple drugs

        Args:
            drug_names: List of drug names to compare
            **kwargs: Additional parameters

        Returns:
            Dict containing safety profile comparison
        """
        try:
            logger.info(f"Comparing safety profiles for drugs: {drug_names}")

            # Placeholder implementation - will be implemented in later tasks
            return {
                "success": True,
                "tool_name": "compare_drug_safety_profiles",
                "query_parameters": {"drug_names": drug_names, **kwargs},
                "message": "Drug safety comparison - implementation pending in task 7",
                "timestamp": time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime()),
            }

        except Exception as e:
            logger.error(f"Error comparing drug safety profiles: {str(e)}")
            return self._create_error_response("compare_drug_safety_profiles", str(e))

    def get_adverse_event_timeline(self, drug_name: str, **kwargs) -> Dict[str, Any]:
        """
        Get temporal trends for adverse events associated with a drug

        Args:
            drug_name: Name of the drug to analyze
            **kwargs: Additional parameters

        Returns:
            Dict containing timeline analysis
        """
        try:
            logger.info(f"Generating adverse event timeline for drug: {drug_name}")

            # Placeholder implementation - will be implemented in later tasks
            return {
                "success": True,
                "tool_name": "get_adverse_event_timeline",
                "query_parameters": {"drug_name": drug_name, **kwargs},
                "message": "Adverse event timeline analysis - implementation pending in task 7",
                "timestamp": time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime()),
            }

        except Exception as e:
            logger.error(f"Error generating adverse event timeline: {str(e)}")
            return self._create_error_response("get_adverse_event_timeline", str(e))

    def _build_adverse_events_query(
        self, drug_name: str, filters: Dict[str, Any]
    ) -> str:
        """Build optimized Athena SQL query for adverse events search"""

        # Basic query structure - will be enhanced in later tasks
        base_query = f"""
        SELECT 
            d.drugname,
            d.prod_ai,
            r.pt as adverse_event,
            demo.age_grp,
            demo.sex,
            demo.reporter_country,
            o.outc_cod as outcome,
            COUNT(*) as event_count
        FROM {self.database}.faers_drug d
        JOIN {self.database}.faers_reac r ON d.primaryid = r.primaryid
        JOIN {self.database}.faers_demo demo ON d.primaryid = demo.primaryid
        LEFT JOIN {self.database}.faers_outc o ON d.primaryid = o.primaryid
        WHERE (LOWER(d.drugname) LIKE '%{drug_name.lower()}%'
            OR LOWER(d.prod_ai) LIKE '%{drug_name.lower()}%')
        """

        # Add filters - will be enhanced in later tasks
        limit = filters.get("limit", 50)

        query = f"""
        {base_query}
        GROUP BY d.drugname, d.prod_ai, r.pt, demo.age_grp, demo.sex, demo.reporter_country, o.outc_cod
        ORDER BY event_count DESC
        LIMIT {limit}
        """

        return query

    def _execute_athena_query(self, query: str) -> List[Dict[str, Any]]:
        """Execute Athena query with proper error handling and retry logic"""

        query_execution_id = None

        try:
            logger.info(f"Executing Athena query in workgroup '{self.workgroup}'")
            logger.debug(f"Query: {query}")

            # Start query execution with retry logic
            for attempt in range(MAX_RETRIES):
                try:
                    response = self.athena_client.start_query_execution(
                        QueryString=query,
                        QueryExecutionContext={"Database": self.database},
                        ResultConfiguration={"OutputLocation": self.output_location},
                        WorkGroup=self.workgroup,
                    )

                    query_execution_id = response["QueryExecutionId"]
                    logger.info(
                        f"Started Athena query: {query_execution_id} (attempt {attempt + 1})"
                    )
                    break

                except ClientError as e:
                    error_code = e.response["Error"]["Code"]
                    if (
                        error_code
                        in ["TooManyRequestsException", "ThrottlingException"]
                        and attempt < MAX_RETRIES - 1
                    ):
                        wait_time = (2**attempt) + 1  # Exponential backoff
                        logger.warning(
                            f"Query throttled, retrying in {wait_time} seconds..."
                        )
                        continue
                    else:
                        raise

            if not query_execution_id:
                raise Exception("Failed to start query execution after retries")

            # Wait for query completion with timeout
            max_wait_time = REQUEST_TIMEOUT
            wait_time = 0
            check_interval = 2  # Start with 2 second intervals

            while wait_time < max_wait_time:
                try:
                    response = self.athena_client.get_query_execution(
                        QueryExecutionId=query_execution_id
                    )

                    status = response["QueryExecution"]["Status"]["State"]

                    if status == "SUCCEEDED":
                        # Log query statistics
                        stats = response["QueryExecution"].get("Statistics", {})
                        data_scanned = stats.get("DataScannedInBytes", 0)
                        execution_time = stats.get("TotalExecutionTimeInMillis", 0)

                        logger.info(
                            f"Query completed successfully - Data scanned: {data_scanned} bytes, "
                            f"Execution time: {execution_time}ms"
                        )
                        break

                    elif status in ["FAILED", "CANCELLED"]:
                        error_msg = response["QueryExecution"]["Status"].get(
                            "StateChangeReason", "Unknown error"
                        )
                        failure_reason = response["QueryExecution"]["Status"].get(
                            "AthenaError", {}
                        )

                        logger.error(f"Query failed: {error_msg}")
                        if failure_reason:
                            logger.error(f"Athena error details: {failure_reason}")

                        raise Exception(f"Query failed: {error_msg}")

                    elif status == "QUEUED":
                        logger.debug(f"Query queued, waiting... ({wait_time}s elapsed)")
                    elif status == "RUNNING":
                        logger.debug(f"Query running... ({wait_time}s elapsed)")
                    wait_time += check_interval

                    # Increase check interval gradually to reduce API calls
                    if wait_time > 30:
                        check_interval = 5
                    elif wait_time > 60:
                        check_interval = 10

                except ClientError as e:
                    if e.response["Error"]["Code"] in [
                        "TooManyRequestsException",
                        "ThrottlingException",
                    ]:
                        logger.warning("Query status check throttled, waiting...")
                        wait_time += check_interval * 2
                        continue
                    else:
                        raise

            if wait_time >= max_wait_time:
                logger.error(f"Query timeout after {max_wait_time} seconds")
                # Attempt to cancel the query
                try:
                    self.athena_client.stop_query_execution(
                        QueryExecutionId=query_execution_id
                    )
                    logger.info(f"Cancelled timed-out query: {query_execution_id}")
                except Exception as cancel_error:
                    logger.warning(f"Failed to cancel query: {cancel_error}")

                raise Exception(f"Query timeout after {max_wait_time} seconds")

            # Get query results with pagination
            results = []
            try:
                paginator = self.athena_client.get_paginator("get_query_results")

                for page in paginator.paginate(QueryExecutionId=query_execution_id):
                    # Skip header row (first row)
                    rows = (
                        page["ResultSet"]["Rows"][1:]
                        if page["ResultSet"]["Rows"]
                        else []
                    )

                    for row in rows:
                        result_row = {}
                        for i, col in enumerate(
                            page["ResultSet"]["ResultSetMetadata"]["ColumnInfo"]
                        ):
                            col_name = col["Name"]
                            col_value = (
                                row["Data"][i].get("VarCharValue", "")
                                if i < len(row["Data"])
                                else ""
                            )
                            result_row[col_name] = col_value
                        results.append(result_row)

                logger.info(f"Retrieved {len(results)} result rows")
                return results

            except ClientError as e:
                logger.error(f"Error retrieving query results: {str(e)}")
                raise Exception(f"Failed to retrieve query results: {str(e)}")

        except Exception as e:
            logger.error(f"Error executing Athena query: {str(e)}")

            # Clean up failed query if possible
            if query_execution_id:
                try:
                    self.athena_client.stop_query_execution(
                        QueryExecutionId=query_execution_id
                    )
                except Exception:
                    pass  # Ignore cleanup errors

            # Re-raise with more context
            if "does not exist" in str(e).lower():
                raise Exception(
                    f"Database or table not found. Ensure FAERS data is properly loaded. Error: {str(e)}"
                )
            elif "access denied" in str(e).lower():
                raise Exception(
                    f"Access denied. Check IAM permissions for Athena and S3. Error: {str(e)}"
                )
            elif "timeout" in str(e).lower():
                raise Exception(
                    f"Query timeout. Try reducing the date range or adding more specific filters. Error: {str(e)}"
                )
            else:
                raise Exception(f"Athena query execution failed: {str(e)}")

    def _build_comprehensive_safety_profile(
        self, drug_name: str, comparison_period: str, include_demographics: bool
    ) -> Dict[str, Any]:
        """
        Build comprehensive safety profile analysis for a drug

        Args:
            drug_name: Name of the drug to analyze
            comparison_period: Time period for analysis ('1year', '2years', '5years', 'all')
            include_demographics: Whether to include demographic breakdowns

        Returns:
            Dict containing comprehensive safety profile data
        """
        try:
            logger.info(f"Building comprehensive safety profile for {drug_name}")

            # 1. Aggregate adverse events by MedDRA terms and severity (Requirement 4.1)
            adverse_events_analysis = self._analyze_adverse_events_by_severity(
                drug_name, comparison_period
            )

            # 2. Calculate event frequencies and patient outcome distributions (Requirement 4.2)
            frequency_analysis = self._calculate_event_frequencies_and_outcomes(
                drug_name, comparison_period
            )

            # 3. Generate demographic breakdowns (Requirement 4.2)
            demographic_analysis = {}
            if include_demographics:
                demographic_analysis = self._analyze_demographic_breakdowns(
                    drug_name, comparison_period
                )

            # 4. Temporal trend analysis (Requirement 4.4)
            temporal_analysis = self._analyze_temporal_trends(
                drug_name, comparison_period
            )

            # 5. Statistical significance calculations (Requirement 4.5)
            statistical_analysis = self._calculate_statistical_significance(
                drug_name, adverse_events_analysis
            )

            # Combine all analyses into comprehensive profile
            safety_profile = {
                "drug_name": drug_name,
                "analysis_period": comparison_period,
                "adverse_events_by_severity": adverse_events_analysis,
                "frequency_and_outcomes": frequency_analysis,
                "demographic_breakdown": demographic_analysis,
                "temporal_trends": temporal_analysis,
                "statistical_analysis": statistical_analysis,
                "summary": self._generate_safety_profile_summary(
                    drug_name,
                    adverse_events_analysis,
                    frequency_analysis,
                    demographic_analysis,
                    temporal_analysis,
                    statistical_analysis,
                ),
                "insights": self._generate_safety_profile_insights(
                    drug_name,
                    adverse_events_analysis,
                    frequency_analysis,
                    demographic_analysis,
                    temporal_analysis,
                    statistical_analysis,
                ),
                "recommendations": self._generate_safety_profile_recommendations(
                    drug_name,
                    adverse_events_analysis,
                    frequency_analysis,
                    demographic_analysis,
                    temporal_analysis,
                    statistical_analysis,
                ),
            }

            return safety_profile

        except Exception as e:
            logger.error(f"Error building comprehensive safety profile: {str(e)}")
            raise

    def _analyze_adverse_events_by_severity(
        self, drug_name: str, comparison_period: str
    ) -> Dict[str, Any]:
        """
        Analyze adverse events aggregated by MedDRA terms and severity levels
        Implements Requirement 4.1
        """
        try:
            # Build query for adverse events by severity
            query = self._build_adverse_events_severity_query(
                drug_name, comparison_period
            )
            results = self._execute_athena_query(query)

            # Process results by severity categories
            severity_analysis = {
                "serious_events": [],
                "non_serious_events": [],
                "fatal_events": [],
                "hospitalization_events": [],
                "disability_events": [],
                "other_serious_events": [],
            }

            total_events = 0
            meddra_terms = {}

            for result in results:
                event_count = int(result.get("event_count", 0))
                total_events += event_count

                adverse_event = result.get("adverse_event", "")
                outcome = result.get("outcome", "")

                # Track MedDRA terms
                if adverse_event not in meddra_terms:
                    meddra_terms[adverse_event] = 0
                meddra_terms[adverse_event] += event_count

                # Categorize by severity based on outcome codes
                event_data = {
                    "adverse_event": adverse_event,
                    "outcome": outcome,
                    "event_count": event_count,
                    "percentage": 0,  # Will be calculated after totals
                }

                # FAERS outcome codes: DE=Death, LT=Life-threatening, HO=Hospitalization,
                # DS=Disability, CA=Congenital anomaly, OT=Other serious
                if outcome == "DE":
                    severity_analysis["fatal_events"].append(event_data)
                elif outcome in ["LT", "HO", "DS", "CA", "OT"]:
                    if outcome == "HO":
                        severity_analysis["hospitalization_events"].append(event_data)
                    elif outcome == "DS":
                        severity_analysis["disability_events"].append(event_data)
                    else:
                        severity_analysis["other_serious_events"].append(event_data)
                    severity_analysis["serious_events"].append(event_data)
                else:
                    severity_analysis["non_serious_events"].append(event_data)

            # Calculate percentages
            if total_events > 0:
                for category in severity_analysis:
                    for event in severity_analysis[category]:
                        event["percentage"] = round(
                            (event["event_count"] / total_events) * 100, 2
                        )

            # Sort by frequency
            for category in severity_analysis:
                severity_analysis[category] = sorted(
                    severity_analysis[category],
                    key=lambda x: x["event_count"],
                    reverse=True,
                )

            return {
                "total_events": total_events,
                "unique_meddra_terms": len(meddra_terms),
                "top_meddra_terms": sorted(
                    meddra_terms.items(), key=lambda x: x[1], reverse=True
                )[:10],
                "severity_breakdown": severity_analysis,
                "serious_events_percentage": round(
                    (len(severity_analysis["serious_events"]) / max(total_events, 1))
                    * 100,
                    2,
                ),
            }

        except Exception as e:
            logger.error(f"Error analyzing adverse events by severity: {str(e)}")
            return {"error": str(e), "total_events": 0}

    def _calculate_event_frequencies_and_outcomes(
        self, drug_name: str, comparison_period: str
    ) -> Dict[str, Any]:
        """
        Calculate event frequencies and patient outcome distributions
        Implements Requirement 4.2
        """
        try:
            # Build query for frequency and outcome analysis
            query = self._build_frequency_outcomes_query(drug_name, comparison_period)
            results = self._execute_athena_query(query)

            outcome_distribution = {}
            total_reports = 0

            for result in results:
                outcome = result.get("outcome", "Unknown")
                count = int(result.get("outcome_count", 0))
                total_reports += count

                outcome_distribution[outcome] = {
                    "count": count,
                    "description": self._get_outcome_description(outcome),
                }

            # Calculate percentages
            for outcome in outcome_distribution:
                outcome_distribution[outcome]["percentage"] = round(
                    (outcome_distribution[outcome]["count"] / max(total_reports, 1))
                    * 100,
                    2,
                )

            # Calculate reporting rates and frequencies
            frequency_metrics = self._calculate_frequency_metrics(
                results, total_reports
            )

            return {
                "total_reports": total_reports,
                "outcome_distribution": outcome_distribution,
                "frequency_metrics": frequency_metrics,
                "reporting_rate_analysis": self._analyze_reporting_rates(results),
            }

        except Exception as e:
            logger.error(f"Error calculating event frequencies and outcomes: {str(e)}")
            return {"error": str(e), "total_reports": 0}

    def _analyze_demographic_breakdowns(
        self, drug_name: str, comparison_period: str
    ) -> Dict[str, Any]:
        """
        Generate demographic breakdowns for adverse events
        Implements part of Requirement 4.2
        """
        try:
            # Build query for demographic analysis
            query = self._build_demographic_analysis_query(drug_name, comparison_period)
            results = self._execute_athena_query(query)

            demographic_breakdown = {
                "age_groups": {},
                "gender_distribution": {},
                "geographic_distribution": {},
                "reporter_types": {},
            }

            total_reports = 0

            for result in results:
                count = int(result.get("report_count", 0))
                total_reports += count

                # Age group analysis
                age_group = result.get("age_grp", "Unknown")
                if age_group not in demographic_breakdown["age_groups"]:
                    demographic_breakdown["age_groups"][age_group] = 0
                demographic_breakdown["age_groups"][age_group] += count

                # Gender distribution
                gender = result.get("sex", "Unknown")
                if gender not in demographic_breakdown["gender_distribution"]:
                    demographic_breakdown["gender_distribution"][gender] = 0
                demographic_breakdown["gender_distribution"][gender] += count

                # Geographic distribution
                country = result.get("reporter_country", "Unknown")
                if country not in demographic_breakdown["geographic_distribution"]:
                    demographic_breakdown["geographic_distribution"][country] = 0
                demographic_breakdown["geographic_distribution"][country] += count

            # Calculate percentages for all categories
            for category in demographic_breakdown:
                for key in demographic_breakdown[category]:
                    count = demographic_breakdown[category][key]
                    demographic_breakdown[category][key] = {
                        "count": count,
                        "percentage": round((count / max(total_reports, 1)) * 100, 2),
                    }

            return {
                "total_reports": total_reports,
                "breakdown": demographic_breakdown,
                "risk_populations": self._identify_risk_populations(
                    demographic_breakdown
                ),
            }

        except Exception as e:
            logger.error(f"Error analyzing demographic breakdowns: {str(e)}")
            return {"error": str(e), "total_reports": 0}

    def _analyze_temporal_trends(
        self, drug_name: str, comparison_period: str
    ) -> Dict[str, Any]:
        """
        Analyze safety trends over time periods and quarters
        Implements Requirement 4.4
        """
        try:
            # Build query for temporal analysis
            query = self._build_temporal_trends_query(drug_name, comparison_period)
            results = self._execute_athena_query(query)

            quarterly_trends = {}
            yearly_trends = {}

            for result in results:
                year = result.get("year", "")
                quarter = result.get("quarter", "")
                count = int(result.get("report_count", 0))

                # Quarterly trends
                quarter_key = f"{year}-{quarter}"
                if quarter_key not in quarterly_trends:
                    quarterly_trends[quarter_key] = 0
                quarterly_trends[quarter_key] += count

                # Yearly trends
                if year not in yearly_trends:
                    yearly_trends[year] = 0
                yearly_trends[year] += count

            # Calculate trend analysis
            trend_analysis = self._calculate_trend_metrics(
                quarterly_trends, yearly_trends
            )

            return {
                "quarterly_trends": quarterly_trends,
                "yearly_trends": yearly_trends,
                "trend_analysis": trend_analysis,
                "trend_insights": self._generate_trend_insights(
                    quarterly_trends, yearly_trends, trend_analysis
                ),
            }

        except Exception as e:
            logger.error(f"Error analyzing temporal trends: {str(e)}")
            return {"error": str(e)}

    def _calculate_statistical_significance(
        self, drug_name: str, adverse_events_analysis: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Calculate statistical significance for safety metrics
        Implements Requirement 4.5 - identify patient populations with higher adverse event rates
        """
        try:
            # Calculate basic statistical metrics
            total_events = adverse_events_analysis.get("total_events", 0)
            serious_events = len(
                adverse_events_analysis.get("severity_breakdown", {}).get(
                    "serious_events", []
                )
            )

            if total_events == 0:
                return {"error": "No events available for statistical analysis"}

            # Calculate rates and confidence intervals
            serious_event_rate = (
                serious_events / total_events if total_events > 0 else 0
            )

            # Simple confidence interval calculation (95% CI for proportion)
            import math

            if total_events > 0 and serious_event_rate > 0:
                z_score = 1.96  # 95% confidence
                margin_of_error = z_score * math.sqrt(
                    (serious_event_rate * (1 - serious_event_rate)) / total_events
                )
                ci_lower = max(0, serious_event_rate - margin_of_error)
                ci_upper = min(1, serious_event_rate + margin_of_error)
            else:
                ci_lower = ci_upper = 0

            # Risk ratio calculations (compared to baseline population)
            risk_metrics = {
                "serious_event_rate": round(serious_event_rate * 100, 2),
                "confidence_interval_95": {
                    "lower": round(ci_lower * 100, 2),
                    "upper": round(ci_upper * 100, 2),
                },
                "total_events_analyzed": total_events,
                "serious_events_count": serious_events,
            }

            # Statistical significance indicators
            significance_indicators = self._calculate_significance_indicators(
                adverse_events_analysis
            )

            return {
                "risk_metrics": risk_metrics,
                "significance_indicators": significance_indicators,
                "statistical_notes": [
                    "Confidence intervals calculated using normal approximation",
                    "Statistical significance based on event frequency and severity",
                    "Results should be interpreted in clinical context",
                ],
            }

        except Exception as e:
            logger.error(f"Error calculating statistical significance: {str(e)}")
            return {"error": str(e)}

    def _process_adverse_events_results(
        self, results: List[Dict[str, Any]], drug_name: str
    ) -> Dict[str, Any]:
        """Process raw Athena results into agent-friendly format"""

        if not results:
            return {
                "events": [],
                "summary": {
                    "total_events": 0,
                    "message": f"No adverse events found for {drug_name}",
                },
                "insights": [
                    f"No adverse event data available for {drug_name} in the FAERS database"
                ],
                "recommendations": [
                    "Try searching with alternative drug names or active ingredients"
                ],
            }

        # Basic processing - will be enhanced in later tasks
        processed_events = []
        total_events = 0

        for result in results:
            event_count = int(result.get("event_count", 0))
            total_events += event_count

            processed_events.append(
                {
                    "drug_name": result.get("drugname", ""),
                    "active_ingredient": result.get("prod_ai", ""),
                    "adverse_event": result.get("adverse_event", ""),
                    "patient_age_group": result.get("age_grp", ""),
                    "patient_sex": result.get("sex", ""),
                    "reporter_country": result.get("reporter_country", ""),
                    "outcome": result.get("outcome", ""),
                    "event_count": event_count,
                }
            )

        # Generate basic insights
        top_events = sorted(
            processed_events, key=lambda x: x["event_count"], reverse=True
        )[:5]

        insights = [
            f"Found {total_events} total adverse event reports for {drug_name}",
            f"Most frequently reported adverse event: {top_events[0]['adverse_event']} ({top_events[0]['event_count']} reports)"
            if top_events
            else "No events found",
        ]

        recommendations = [
            "Review the most frequently reported adverse events for safety assessment",
            "Consider patient demographics when evaluating risk factors",
        ]

        return {
            "events": processed_events,
            "summary": {
                "total_events": total_events,
                "unique_adverse_events": len(
                    set(e["adverse_event"] for e in processed_events)
                ),
                "top_adverse_events": [e["adverse_event"] for e in top_events[:3]],
            },
            "insights": insights,
            "recommendations": recommendations,
        }

    def _build_adverse_events_severity_query(
        self, drug_name: str, comparison_period: str
    ) -> str:
        """Build query for adverse events by severity analysis"""

        # Date filter based on comparison period
        date_filter = self._get_date_filter(comparison_period)

        query = f"""
        SELECT 
            r.pt as adverse_event,
            o.outc_cod as outcome,
            COUNT(*) as event_count
        FROM {self.database}.faers_drug d
        JOIN {self.database}.faers_reac r ON d.primaryid = r.primaryid
        JOIN {self.database}.faers_demo demo ON d.primaryid = demo.primaryid
        LEFT JOIN {self.database}.faers_outc o ON d.primaryid = o.primaryid
        WHERE (LOWER(d.drugname) LIKE '%{drug_name.lower()}%'
            OR LOWER(d.prod_ai) LIKE '%{drug_name.lower()}%')
            {date_filter}
        GROUP BY r.pt, o.outc_cod
        ORDER BY event_count DESC
        LIMIT 500
        """

        return query

    def _build_frequency_outcomes_query(
        self, drug_name: str, comparison_period: str
    ) -> str:
        """Build query for frequency and outcome analysis"""

        date_filter = self._get_date_filter(comparison_period)

        query = f"""
        SELECT 
            o.outc_cod as outcome,
            COUNT(*) as outcome_count
        FROM {self.database}.faers_drug d
        JOIN {self.database}.faers_demo demo ON d.primaryid = demo.primaryid
        LEFT JOIN {self.database}.faers_outc o ON d.primaryid = o.primaryid
        WHERE (LOWER(d.drugname) LIKE '%{drug_name.lower()}%'
            OR LOWER(d.prod_ai) LIKE '%{drug_name.lower()}%')
            {date_filter}
        GROUP BY o.outc_cod
        ORDER BY outcome_count DESC
        """

        return query

    def _build_demographic_analysis_query(
        self, drug_name: str, comparison_period: str
    ) -> str:
        """Build query for demographic breakdown analysis"""

        date_filter = self._get_date_filter(comparison_period)

        query = f"""
        SELECT 
            demo.age_grp,
            demo.sex,
            demo.reporter_country,
            COUNT(*) as report_count
        FROM {self.database}.faers_drug d
        JOIN {self.database}.faers_demo demo ON d.primaryid = demo.primaryid
        WHERE (LOWER(d.drugname) LIKE '%{drug_name.lower()}%'
            OR LOWER(d.prod_ai) LIKE '%{drug_name.lower()}%')
            {date_filter}
        GROUP BY demo.age_grp, demo.sex, demo.reporter_country
        ORDER BY report_count DESC
        LIMIT 200
        """

        return query

    def _build_temporal_trends_query(
        self, drug_name: str, comparison_period: str
    ) -> str:
        """Build query for temporal trend analysis"""

        date_filter = self._get_date_filter(comparison_period)

        query = f"""
        SELECT 
            demo.year,
            demo.quarter,
            COUNT(*) as report_count
        FROM {self.database}.faers_drug d
        JOIN {self.database}.faers_demo demo ON d.primaryid = demo.primaryid
        WHERE (LOWER(d.drugname) LIKE '%{drug_name.lower()}%'
            OR LOWER(d.prod_ai) LIKE '%{drug_name.lower()}%')
            {date_filter}
        GROUP BY demo.year, demo.quarter
        ORDER BY demo.year, demo.quarter
        """

        return query

    def _get_date_filter(self, comparison_period: str) -> str:
        """Generate date filter SQL based on comparison period"""

        if comparison_period == "all":
            return ""

        # Calculate date ranges based on period
        current_year = datetime.now().year

        if comparison_period == "1year":
            start_year = current_year - 1
            return f" AND demo.year >= '{start_year}'"
        elif comparison_period == "2years":
            start_year = current_year - 2
            return f" AND demo.year >= '{start_year}'"
        elif comparison_period == "5years":
            start_year = current_year - 5
            return f" AND demo.year >= '{start_year}'"
        else:
            return ""

    def _get_outcome_description(self, outcome_code: str) -> str:
        """Get human-readable description for FAERS outcome codes"""

        outcome_descriptions = {
            "DE": "Death",
            "LT": "Life-threatening",
            "HO": "Hospitalization - initial or prolonged",
            "DS": "Disability",
            "CA": "Congenital anomaly",
            "OT": "Other serious important medical event",
            "RI": "Required intervention to prevent permanent impairment/damage",
        }

        return outcome_descriptions.get(
            outcome_code, f"Unknown outcome ({outcome_code})"
        )

    def _calculate_frequency_metrics(
        self, results: List[Dict[str, Any]], total_reports: int
    ) -> Dict[str, Any]:
        """Calculate frequency metrics for adverse events"""

        if total_reports == 0:
            return {"error": "No reports available for frequency calculation"}

        # Calculate basic frequency metrics
        unique_outcomes = len(set(r.get("outcome", "") for r in results))

        return {
            "total_reports": total_reports,
            "unique_outcomes": unique_outcomes,
            "average_reports_per_outcome": round(
                total_reports / max(unique_outcomes, 1), 2
            ),
        }

    def _analyze_reporting_rates(self, results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze reporting rate patterns"""

        # Basic reporting rate analysis
        total_outcomes = len(results)

        if total_outcomes == 0:
            return {"message": "No outcomes available for reporting rate analysis"}

        return {
            "total_outcome_records": total_outcomes,
            "analysis_note": "Reporting rates calculated based on available FAERS data",
        }

    def _identify_risk_populations(
        self, demographic_breakdown: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Identify high-risk patient populations from demographic data"""

        risk_populations = []

        # Analyze age groups for high-risk populations
        age_groups = demographic_breakdown.get("age_groups", {})
        if age_groups:
            # Find age groups with higher than average reporting rates
            avg_percentage = 100 / len(age_groups) if age_groups else 0

            for age_group, data in age_groups.items():
                if data["percentage"] > avg_percentage * 1.5:  # 50% above average
                    risk_populations.append(
                        {
                            "population": f"Age group: {age_group}",
                            "risk_factor": "Higher than average adverse event reporting rate",
                            "percentage": data["percentage"],
                            "count": data["count"],
                        }
                    )

        # Analyze gender distribution
        gender_dist = demographic_breakdown.get("gender_distribution", {})
        if gender_dist and len(gender_dist) > 1:
            # Find gender with disproportionate reporting
            for gender, data in gender_dist.items():
                if data["percentage"] > 60:  # Significantly skewed
                    risk_populations.append(
                        {
                            "population": f"Gender: {gender}",
                            "risk_factor": "Disproportionate adverse event reporting",
                            "percentage": data["percentage"],
                            "count": data["count"],
                        }
                    )

        return risk_populations

    def _calculate_trend_metrics(
        self, quarterly_trends: Dict[str, int], yearly_trends: Dict[str, int]
    ) -> Dict[str, Any]:
        """Calculate trend analysis metrics"""

        if not quarterly_trends and not yearly_trends:
            return {"message": "No trend data available"}

        trend_analysis = {}

        # Yearly trend analysis
        if len(yearly_trends) > 1:
            years = sorted(yearly_trends.keys())
            recent_years = years[-2:] if len(years) >= 2 else years

            if len(recent_years) == 2:
                older_year_count = yearly_trends[recent_years[0]]
                recent_year_count = yearly_trends[recent_years[1]]

                if older_year_count > 0:
                    trend_change = (
                        (recent_year_count - older_year_count) / older_year_count
                    ) * 100
                    trend_analysis["yearly_trend"] = {
                        "direction": "increasing"
                        if trend_change > 5
                        else "decreasing"
                        if trend_change < -5
                        else "stable",
                        "change_percentage": round(trend_change, 2),
                        "comparison": f"{recent_years[0]} to {recent_years[1]}",
                    }

        # Quarterly trend analysis
        if len(quarterly_trends) > 1:
            quarters = sorted(quarterly_trends.keys())
            recent_quarters = quarters[-4:] if len(quarters) >= 4 else quarters

            trend_analysis["quarterly_pattern"] = {
                "recent_quarters": {q: quarterly_trends[q] for q in recent_quarters},
                "trend_note": "Based on most recent quarterly data available",
            }

        return trend_analysis

    def _generate_trend_insights(
        self,
        quarterly_trends: Dict[str, int],
        yearly_trends: Dict[str, int],
        trend_analysis: Dict[str, Any],
    ) -> List[str]:
        """Generate insights from temporal trend analysis"""

        insights = []

        if not quarterly_trends and not yearly_trends:
            insights.append("No temporal trend data available for analysis")
            return insights

        # Yearly insights
        yearly_trend = trend_analysis.get("yearly_trend", {})
        if yearly_trend:
            direction = yearly_trend.get("direction", "stable")
            change_pct = yearly_trend.get("change_percentage", 0)

            if direction == "increasing":
                insights.append(
                    f"Adverse event reports are increasing year-over-year ({change_pct:+.1f}%)"
                )
            elif direction == "decreasing":
                insights.append(
                    f"Adverse event reports are decreasing year-over-year ({change_pct:+.1f}%)"
                )
            else:
                insights.append(
                    "Adverse event reporting rates appear stable year-over-year"
                )

        # Quarterly insights
        if quarterly_trends:
            total_quarters = len(quarterly_trends)
            insights.append(
                f"Temporal analysis covers {total_quarters} quarters of FAERS data"
            )

            if total_quarters >= 4:
                recent_quarters = sorted(quarterly_trends.keys())[-4:]
                recent_avg = sum(quarterly_trends[q] for q in recent_quarters) / len(
                    recent_quarters
                )
                insights.append(
                    f"Average reports per quarter (recent 4 quarters): {recent_avg:.1f}"
                )

        return insights

    def _calculate_significance_indicators(
        self, adverse_events_analysis: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Calculate statistical significance indicators"""

        total_events = adverse_events_analysis.get("total_events", 0)
        severity_breakdown = adverse_events_analysis.get("severity_breakdown", {})

        if total_events == 0:
            return {"message": "No events available for significance analysis"}

        # Calculate significance indicators
        serious_events_count = len(severity_breakdown.get("serious_events", []))
        fatal_events_count = len(severity_breakdown.get("fatal_events", []))

        indicators = {
            "sample_size_adequacy": "adequate" if total_events >= 30 else "limited",
            "serious_event_signal": "strong"
            if serious_events_count > total_events * 0.1
            else "moderate"
            if serious_events_count > 0
            else "weak",
            "fatal_event_signal": "present" if fatal_events_count > 0 else "absent",
            "statistical_power": "high"
            if total_events >= 100
            else "moderate"
            if total_events >= 30
            else "low",
        }

        return indicators

    def _generate_safety_profile_summary(
        self,
        drug_name: str,
        adverse_events: Dict,
        frequency: Dict,
        demographics: Dict,
        temporal: Dict,
        statistical: Dict,
    ) -> Dict[str, Any]:
        """Generate comprehensive safety profile summary"""

        total_events = adverse_events.get("total_events", 0)
        serious_events_pct = adverse_events.get("serious_events_percentage", 0)

        summary = {
            "drug_name": drug_name,
            "total_adverse_events": total_events,
            "serious_events_percentage": serious_events_pct,
            "unique_meddra_terms": adverse_events.get("unique_meddra_terms", 0),
            "analysis_completeness": "comprehensive" if total_events > 0 else "limited",
        }

        # Add top safety concerns
        top_meddra = adverse_events.get("top_meddra_terms", [])
        if top_meddra:
            summary["top_safety_concerns"] = [term[0] for term in top_meddra[:5]]

        # Add demographic insights
        if demographics.get("total_reports", 0) > 0:
            risk_pops = demographics.get("risk_populations", [])
            if risk_pops:
                summary["identified_risk_populations"] = len(risk_pops)

        return summary

    def _generate_safety_profile_insights(
        self,
        drug_name: str,
        adverse_events: Dict,
        frequency: Dict,
        demographics: Dict,
        temporal: Dict,
        statistical: Dict,
    ) -> List[str]:
        """Generate actionable insights from safety profile analysis"""

        insights = []

        total_events = adverse_events.get("total_events", 0)

        if total_events == 0:
            insights.append(
                f"No adverse event data found for {drug_name} in FAERS database"
            )
            return insights

        # Event volume insights
        insights.append(
            f"Analysis based on {total_events} adverse event reports for {drug_name}"
        )

        # Severity insights
        serious_pct = adverse_events.get("serious_events_percentage", 0)
        if serious_pct > 20:
            insights.append(
                f"High proportion of serious adverse events ({serious_pct}%) - requires careful monitoring"
            )
        elif serious_pct > 10:
            insights.append(
                f"Moderate proportion of serious adverse events ({serious_pct}%) - standard monitoring recommended"
            )
        else:
            insights.append(
                f"Low proportion of serious adverse events ({serious_pct}%)"
            )

        # MedDRA term insights
        unique_terms = adverse_events.get("unique_meddra_terms", 0)
        if unique_terms > 50:
            insights.append(
                f"Diverse adverse event profile with {unique_terms} unique MedDRA terms"
            )

        # Top safety concerns
        top_meddra = adverse_events.get("top_meddra_terms", [])
        if top_meddra:
            top_event = top_meddra[0]
            insights.append(
                f"Most frequently reported adverse event: {top_event[0]} ({top_event[1]} reports)"
            )

        # Demographic insights
        risk_populations = demographics.get("risk_populations", [])
        if risk_populations:
            insights.append(
                f"Identified {len(risk_populations)} high-risk patient populations"
            )
            for risk_pop in risk_populations[:2]:  # Top 2 risk populations
                insights.append(
                    f"- {risk_pop['population']}: {risk_pop['percentage']}% of reports"
                )

        # Temporal insights
        trend_insights = temporal.get("trend_insights", [])
        insights.extend(trend_insights[:2])  # Add top 2 temporal insights

        # Statistical insights
        risk_metrics = statistical.get("risk_metrics", {})
        if risk_metrics:
            serious_rate = risk_metrics.get("serious_event_rate", 0)
            ci = risk_metrics.get("confidence_interval_95", {})
            if ci:
                insights.append(
                    f"Serious adverse event rate: {serious_rate}% (95% CI: {ci.get('lower', 0)}-{ci.get('upper', 0)}%)"
                )

        return insights

    def _generate_safety_profile_recommendations(
        self,
        drug_name: str,
        adverse_events: Dict,
        frequency: Dict,
        demographics: Dict,
        temporal: Dict,
        statistical: Dict,
    ) -> List[str]:
        """Generate actionable recommendations from safety profile analysis"""

        recommendations = []

        total_events = adverse_events.get("total_events", 0)

        if total_events == 0:
            recommendations.extend(
                [
                    "Consider searching with alternative drug names or active ingredients",
                    "Verify drug name spelling and try brand name variations",
                    "Check if FAERS data is available for the specified time period",
                ]
            )
            return recommendations

        # Severity-based recommendations
        serious_pct = adverse_events.get("serious_events_percentage", 0)
        if serious_pct > 20:
            recommendations.extend(
                [
                    "Implement enhanced pharmacovigilance monitoring due to high serious event rate",
                    "Consider risk evaluation and mitigation strategies (REMS)",
                    "Review prescribing information for adequate safety warnings",
                ]
            )
        elif serious_pct > 10:
            recommendations.extend(
                [
                    "Maintain standard pharmacovigilance monitoring",
                    "Monitor for emerging safety signals in future reports",
                ]
            )

        # Population-specific recommendations
        risk_populations = demographics.get("risk_populations", [])
        if risk_populations:
            recommendations.append(
                "Consider targeted safety monitoring for identified high-risk populations:"
            )
            for risk_pop in risk_populations[:3]:  # Top 3 risk populations
                recommendations.append(
                    f"- Monitor {risk_pop['population']} more closely"
                )

        # Temporal trend recommendations
        yearly_trend = temporal.get("trend_analysis", {}).get("yearly_trend", {})
        if yearly_trend:
            direction = yearly_trend.get("direction", "stable")
            if direction == "increasing":
                recommendations.append(
                    "Investigate factors contributing to increasing adverse event reports"
                )
            elif direction == "decreasing":
                recommendations.append(
                    "Continue current safety monitoring practices - trends appear favorable"
                )

        # Statistical power recommendations
        significance = statistical.get("significance_indicators", {})
        statistical_power = significance.get("statistical_power", "unknown")
        if statistical_power == "low":
            recommendations.append(
                "Consider collecting additional safety data to improve statistical power"
            )

        # General recommendations
        recommendations.extend(
            [
                "Regularly review and update safety profile as new data becomes available",
                "Consider comparative safety analysis with similar therapeutic agents",
                "Ensure healthcare providers are aware of key safety findings",
            ]
        )

        return recommendations

    def _create_error_response(
        self, tool_name: str, error_message: str, **kwargs
    ) -> Dict[str, Any]:
        """Create standardized error response with contextual suggestions"""

        # Categorize error and provide specific suggestions
        suggestions = []
        error_category = "UNKNOWN_ERROR"

        error_lower = error_message.lower()

        if "not found" in error_lower or "does not exist" in error_lower:
            error_category = "DATA_NOT_FOUND"
            suggestions = [
                "Check drug name spelling and try alternative names",
                "Verify FAERS data is loaded for the specified time period",
                "Try searching with generic name instead of brand name",
                "Use partial drug name matching",
            ]
        elif "access denied" in error_lower or "permission" in error_lower:
            error_category = "ACCESS_DENIED"
            suggestions = [
                "Verify IAM permissions for Athena and S3 access",
                "Check that the Lambda execution role has proper policies",
                "Ensure S3 buckets and Glue database are accessible",
            ]
        elif "timeout" in error_lower:
            error_category = "QUERY_TIMEOUT"
            suggestions = [
                "Reduce the date range for your search",
                "Add more specific filters to limit results",
                "Try searching for a smaller result set",
                "Consider breaking large queries into smaller ones",
            ]
        elif "throttl" in error_lower or "too many requests" in error_lower:
            error_category = "RATE_LIMITED"
            suggestions = [
                "Wait a moment and retry the request",
                "Reduce the frequency of queries",
                "Consider implementing exponential backoff",
            ]
        elif "invalid" in error_lower or "malformed" in error_lower:
            error_category = "INVALID_PARAMETERS"
            suggestions = [
                "Check parameter format and values",
                "Verify date formats are correct (YYYY-MM-DD)",
                "Ensure required parameters are provided",
                "Review parameter documentation",
            ]
        else:
            suggestions = [
                "Check drug name spelling and format",
                "Verify FAERS data is available for the specified time period",
                "Try with alternative search parameters",
                "Contact support if the issue persists",
            ]

        # Add any additional context from kwargs
        query_parameters = kwargs.get("query_parameters", {})

        return {
            "success": False,
            "tool_name": tool_name,
            "error": error_message,
            "error_category": error_category,
            "suggestions": suggestions,
            "query_parameters": query_parameters,
            "health_status": self._health_status,
            "timestamp": datetime.utcnow().isoformat(),
        }


# Initialize the tool globally for reuse across invocations
faers_tool = None


def get_faers_tool():
    """Get or create FAERS tool instance with proper error handling"""
    global faers_tool
    if faers_tool is None:
        try:
            faers_tool = FAERSSearchTool()
            logger.info("FAERS tool initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize FAERS tool: {str(e)}")
            raise
    return faers_tool


def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    AWS Lambda handler for Amazon Bedrock AgentCore Gateway tool invocations

    AgentCore Gateway sends only the tool parameters, not the tool name.
    We need to infer the tool from the parameter structure.

    Args:
        event: Lambda event containing tool invocation parameters
        context: Lambda context object

    Returns:
        Dict containing tool response in AgentCore Gateway format
    """

    try:
        logger.info(f"Received event: {json.dumps(event, default=str)}")

        # Parse event to extract tool name and parameters
        tool_name, parameters = parse_event_for_tool_invocation(event)

        logger.info(f"Parsed tool_name: '{tool_name}', parameters: {parameters}")

        if not tool_name:
            # Try to infer tool from parameters if parsing failed
            tool_name = infer_tool_from_parameters(event)
            parameters = event

        if not tool_name:
            error_msg = f"Could not infer tool from parameters: {list(event.keys())}"
            logger.error(error_msg)
            return create_error_response(error_msg, event)

        # Get FAERS tool instance
        try:
            tool_instance = get_faers_tool()
        except Exception as e:
            logger.error(f"Failed to get FAERS tool instance: {str(e)}")
            return create_error_response(f"Tool initialization failed: {str(e)}", event)

        # Route to appropriate tool function
        result = route_tool_call(tool_name, parameters, tool_instance)

        logger.info(f"Tool execution result: {json.dumps(result, default=str)}")

        # Return response in the format expected by AgentCore Gateway
        return create_success_response(result, event)

    except Exception as e:
        logger.error(f"Lambda handler error: {str(e)}", exc_info=True)
        return create_error_response(f"Internal error: {str(e)}", event)


def infer_tool_from_parameters(event: Dict[str, Any]) -> Optional[str]:
    """
    Infer the tool name from the parameter structure since AgentCore Gateway
    only sends parameters, not the tool name.

    Args:
        event: Event containing only the tool parameters

    Returns:
        Inferred tool name or None
    """
    event_keys = set(event.keys())

    # Tool 1: search_adverse_events_by_drug - has drug_name parameter
    if "drug_name" in event_keys and "drug_names" not in event_keys:
        # Check for specific parameters that distinguish this tool
        if any(
            key in event_keys for key in ["date_range", "severity_filter", "age_group"]
        ):
            return "search_adverse_events_by_drug"
        # If just drug_name, could be multiple tools - check for other indicators
        if len(event_keys) == 1 or "limit" in event_keys:
            return "search_adverse_events_by_drug"

    # Tool 2: get_drug_safety_profile - has drug_name and safety-specific parameters
    if "drug_name" in event_keys and any(
        key in event_keys for key in ["comparison_period", "include_demographics"]
    ):
        return "get_drug_safety_profile"

    # Tool 3: search_patient_risk_factors - has filters parameter
    if "filters" in event_keys:
        return "search_patient_risk_factors"

    # Tool 4: compare_drug_safety_profiles - has drug_names (plural) parameter
    if "drug_names" in event_keys:
        return "compare_drug_safety_profiles"

    # Tool 5: get_adverse_event_timeline - has drug_name and timeline-specific parameters
    if "drug_name" in event_keys and any(
        key in event_keys for key in ["time_granularity", "event_types"]
    ):
        return "get_adverse_event_timeline"

    # Health check - no parameters or just basic ones
    if len(event_keys) == 0 or event_keys == {"health_check"}:
        return "health_check"

    logger.warning(f"Could not infer tool from parameters: {event_keys}")
    return None


def parse_event_for_tool_invocation(
    event: Dict[str, Any],
) -> tuple[Optional[str], Dict[str, Any]]:
    """
    Parse the Lambda event to extract tool name and parameters

    This function handles multiple possible event formats from different sources:
    - Bedrock Agent action groups (function-based and API-based)
    - Direct MCP tool invocations
    - AgentCore Gateway formats
    - Test formats

    Args:
        event: Lambda event dictionary

    Returns:
        Tuple of (tool_name, parameters)
    """
    tool_name = None
    parameters = {}

    # Method 1: Function-based action group format (Bedrock Agents)
    if "function" in event:
        tool_name = event.get("function")
        params_array = event.get("parameters", [])
        for param in params_array:
            if isinstance(param, dict) and "name" in param and "value" in param:
                parameters[param["name"]] = param["value"]
        logger.info(f"Parsed as function-based action group: {tool_name}")
        return tool_name, parameters

    # Method 2: API-based action group format (Bedrock Agents)
    if "apiPath" in event:
        api_path = event.get("apiPath", "")
        tool_name = api_path.strip("/")

        # Extract from request body
        if "requestBody" in event and event["requestBody"]:
            content = event["requestBody"].get("content", {})
            for content_type, content_data in content.items():
                properties = content_data.get("properties", [])
                for prop in properties:
                    if isinstance(prop, dict) and "name" in prop and "value" in prop:
                        parameters[prop["name"]] = prop["value"]

        # Also check parameters array
        params_array = event.get("parameters", [])
        for param in params_array:
            if isinstance(param, dict) and "name" in param and "value" in param:
                parameters[param["name"]] = param["value"]

        logger.info(f"Parsed as API-based action group: {tool_name}")
        return tool_name, parameters

    # Method 3: Direct MCP tool invocation
    if "name" in event and "arguments" in event:
        tool_name = event["name"]
        parameters = event.get("arguments", {})
        logger.info(f"Parsed as MCP tool invocation: {tool_name}")
        return tool_name, parameters

    # Method 4: Simple tool invocation (for testing)
    if "tool_name" in event:
        tool_name = event["tool_name"]
        parameters = event.get("parameters", {})
        logger.info(f"Parsed as simple tool invocation: {tool_name}")
        return tool_name, parameters

    # Method 5: Alternative naming conventions
    possible_tool_names = ["toolName", "functionName", "method", "action"]
    possible_param_names = ["arguments", "parameters", "input", "data", "payload"]

    for name_field in possible_tool_names:
        if name_field in event:
            tool_name = event[name_field]
            break

    for param_field in possible_param_names:
        if param_field in event:
            param_data = event[param_field]
            if isinstance(param_data, dict):
                parameters = param_data
            elif isinstance(param_data, list):
                # Convert array format to dict
                for param in param_data:
                    if isinstance(param, dict) and "name" in param and "value" in param:
                        parameters[param["name"]] = param["value"]
            break

    if tool_name:
        logger.info(f"Parsed using alternative naming: {tool_name}")
        return tool_name, parameters

    logger.warning(
        f"Could not parse tool invocation from event. Keys: {list(event.keys())}"
    )
    return tool_name, parameters


def route_tool_call(
    tool_name: str, parameters: Dict[str, Any], tool_instance: FAERSSearchTool
) -> Dict[str, Any]:
    """
    Route tool calls to the appropriate FAERS search function

    Args:
        tool_name: Name of the tool to invoke
        parameters: Parameters for the tool
        tool_instance: FAERSSearchTool instance

    Returns:
        Dict: Tool execution result
    """
    # Normalize tool name (remove prefixes that might be added by AgentCore)
    normalized_tool_name = tool_name.replace("FAERSSearchTool___", "").replace(
        "FAERSSearchTool_", ""
    )

    logger.info(
        f"Routing tool call: {normalized_tool_name} with parameters: {parameters}"
    )

    try:
        if normalized_tool_name == "search_adverse_events_by_drug":
            drug_name = parameters.get("drug_name", "")
            if not drug_name:
                raise ValueError("drug_name parameter is required")
            # Remove drug_name from parameters to avoid duplicate argument
            kwargs = {k: v for k, v in parameters.items() if k != "drug_name"}
            return tool_instance.search_adverse_events_by_drug(drug_name, **kwargs)

        elif normalized_tool_name == "get_drug_safety_profile":
            drug_name = parameters.get("drug_name", "")
            if not drug_name:
                raise ValueError("drug_name parameter is required")
            # Remove drug_name from parameters to avoid duplicate argument
            kwargs = {k: v for k, v in parameters.items() if k != "drug_name"}
            return tool_instance.get_drug_safety_profile(drug_name, **kwargs)

        elif normalized_tool_name == "search_patient_risk_factors":
            filters = parameters.get("filters", {})
            # Remove filters from parameters to avoid duplicate argument
            kwargs = {k: v for k, v in parameters.items() if k != "filters"}
            return tool_instance.search_patient_risk_factors(filters, **kwargs)

        elif normalized_tool_name == "compare_drug_safety_profiles":
            drug_names = parameters.get("drug_names", [])
            if not drug_names or len(drug_names) < 2:
                raise ValueError("At least 2 drug names are required for comparison")
            # Remove drug_names from parameters to avoid duplicate argument
            kwargs = {k: v for k, v in parameters.items() if k != "drug_names"}
            return tool_instance.compare_drug_safety_profiles(drug_names, **kwargs)

        elif normalized_tool_name == "get_adverse_event_timeline":
            drug_name = parameters.get("drug_name", "")
            if not drug_name:
                raise ValueError("drug_name parameter is required")
            # Remove drug_name from parameters to avoid duplicate argument
            kwargs = {k: v for k, v in parameters.items() if k != "drug_name"}
            return tool_instance.get_adverse_event_timeline(drug_name, **kwargs)

        elif normalized_tool_name == "health_check":
            return tool_instance.health_check()

        else:
            return {
                "success": False,
                "error": f"Unknown tool: {normalized_tool_name}",
                "available_tools": [
                    "search_adverse_events_by_drug",
                    "get_drug_safety_profile",
                    "search_patient_risk_factors",
                    "compare_drug_safety_profiles",
                    "get_adverse_event_timeline",
                    "health_check",
                ],
                "timestamp": datetime.utcnow().isoformat(),
            }

    except ValueError as e:
        logger.error(f"Parameter validation error: {str(e)}")
        return tool_instance._create_error_response(
            normalized_tool_name, str(e), query_parameters=parameters
        )
    except Exception as e:
        logger.error(f"Tool execution error: {str(e)}")
        return tool_instance._create_error_response(
            normalized_tool_name,
            f"Tool execution failed: {str(e)}",
            query_parameters=parameters,
        )


def create_success_response(
    result: Dict[str, Any], original_event: Dict[str, Any]
) -> Dict[str, Any]:
    """Create success response in AgentCore Gateway format"""
    return {
        "statusCode": 200,
        "body": json.dumps(result, default=str),
        "headers": {"Content-Type": "application/json"},
    }


def create_error_response(
    error_message: str, original_event: Dict[str, Any]
) -> Dict[str, Any]:
    """Create error response in AgentCore Gateway format"""
    return {
        "statusCode": 500,
        "body": json.dumps(
            {
                "success": False,
                "error": error_message,
                "event_keys": list(original_event.keys()),
                "timestamp": datetime.utcnow().isoformat(),
            },
            default=str,
        ),
        "headers": {"Content-Type": "application/json"},
    }


# For backwards compatibility, keep the original handler name
handler = lambda_handler
