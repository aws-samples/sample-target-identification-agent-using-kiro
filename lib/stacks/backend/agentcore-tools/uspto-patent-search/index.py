"""
USPTO Patent Search Tool for Amazon Bedrock AgentCore Gateway

This Lambda function provides comprehensive access to USPTO's patent database
through the USPTO Open Data Portal API. It supports multiple search capabilities for pharmaceutical research
and intellectual property analysis.

The function handles tool invocations from agents and returns structured responses
that agents can use for drug discovery workflows, patent landscape analysis, and prior art research.
"""

import json
import logging
import os
import time
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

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

# USPTO API Configuration
USPTO_BASE_URL = os.environ.get(
    "USPTO_API_BASE_URL", "https://api.uspto.gov/api/v1/patent/applications/search"
)

# Configuration constants
REQUEST_TIMEOUT = int(os.environ.get("REQUEST_TIMEOUT", "30"))
MAX_RETRIES = int(os.environ.get("MAX_RETRIES", "3"))
DEFAULT_LIMIT = 25
MAX_LIMIT = 100

# Rate limiting configuration
RATE_LIMIT_RPS = float(os.environ.get("RATE_LIMIT_RPS", "10"))  # requests per second

class RateLimiter:
    """Simple rate limiter for API calls"""
    def __init__(self, calls_per_second: float):
        self.min_interval = 1.0 / calls_per_second
        self.last_call_time = 0.0
    
    def wait(self):
        """Wait if necessary to respect rate limit"""
        current_time = time.time()
        time_since_last_call = current_time - self.last_call_time
        
        if time_since_last_call < self.min_interval:
            sleep_time = self.min_interval - time_since_last_call
            time.sleep(sleep_time)
        
        self.last_call_time = time.time()

# Initialize rate limiter
rate_limiter = RateLimiter(calls_per_second=RATE_LIMIT_RPS)


class USPTOSearchTool:
    """Main USPTO search tool class for AgentCore Gateway integration"""

    def __init__(self):
        self.base_url = USPTO_BASE_URL
        self.session = self._configure_session()

        # Load configuration
        self.config = self._load_config()
        self.api_key = self._get_api_key()

        # Initialize health check status
        self._health_status = {"initialized": False, "last_check": None}

        # Perform initialization health check
        self._initialize_and_health_check()

        logger.info("USPTOSearchTool initialized successfully")

    def _load_config(self) -> Dict[str, Any]:
        """Load configuration from config.json file"""
        try:
            config_path = os.path.join(os.path.dirname(__file__), "config.json")
            if os.path.exists(config_path):
                with open(config_path, "r") as f:
                    config = json.load(f)
                    logger.info(f"Configuration loaded from {config_path}")
                    return config
        except Exception as e:
            logger.error(f"Error loading configuration: {str(e)}")

        # Return default configuration
        return {
            "uspto_api": {
                "base_url": self.base_url,
                "api_key": os.environ.get("USPTO_API_KEY", "naodxkbhcbsmypujpqjszfkowkpsbl"),
                "timeout_seconds": REQUEST_TIMEOUT,
                "max_results_per_query": MAX_LIMIT,
            }
        }

    def _get_api_key(self) -> str:
        """Get API key from config or environment"""
        # Try config first
        api_key = self.config.get("uspto_api", {}).get("api_key", "naodxkbhcbsmypujpqjszfkowkpsbl")
        if api_key and api_key != "naodxkbhcbsmypujpqjszfkowkpsbl":
            return api_key

        # Try environment variable
        api_key = os.environ.get("USPTO_API_KEY", "naodxkbhcbsmypujpqjszfkowkpsbl")
        if api_key:
            return api_key

        logger.warning("No USPTO API key found")
        return ""

    def _configure_session(self) -> requests.Session:
        """Configure requests session with retry strategy"""
        session = requests.Session()

        # Configure retry strategy
        retry_strategy = Retry(
            total=MAX_RETRIES,
            backoff_factor=1,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["POST"],
        )

        adapter = HTTPAdapter(max_retries=retry_strategy)
        session.mount("http://", adapter)
        session.mount("https://", adapter)

        # Set default headers
        session.headers.update(
            {
                "User-Agent": "Target-ID-Platform-AgentCore/1.0",
                "Content-Type": "application/json",
                "Accept": "application/json",
            }
        )

        return session

    def _initialize_and_health_check(self):
        """Perform initialization and basic health checks"""
        try:
            # Check API key
            if not self.api_key:
                logger.warning("No API key configured - tool may not function properly")
                self._health_status = {
                    "initialized": False,
                    "last_check": datetime.utcnow().isoformat(),
                    "status": "unhealthy",
                    "error": "No API key configured",
                }
                return

            # Test basic connectivity (we'll skip this for now to avoid unnecessary API calls)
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

    def health_check(self) -> Dict[str, Any]:
        """Perform health check and return status"""
        try:
            # Update health check timestamp
            self._health_status["last_check"] = datetime.utcnow().isoformat()

            # Basic configuration check
            if not self.api_key:
                self._health_status["status"] = "unhealthy"
                self._health_status["error"] = "No API key configured"
            else:
                self._health_status["status"] = "healthy"
                if "error" in self._health_status:
                    del self._health_status["error"]

            return {
                "success": True,
                "tool_name": "health_check",
                "health_status": self._health_status,
                "environment": {
                    "base_url": self.base_url,
                    "api_key_configured": bool(self.api_key),
                    "timeout": REQUEST_TIMEOUT,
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

    def search_patents_by_drug_name(self, drug_name: str, **kwargs) -> Dict[str, Any]:
        """
        Search for patents by drug name or compound

        Args:
            drug_name: Name of the drug to search for
            **kwargs: Additional filters (limit)

        Returns:
            Dict containing search results and agent-friendly summary
        """
        try:
            logger.info(f"Searching patents for drug: {drug_name}")

            # Execute search
            results = self._execute_patent_search(
                drug_name, kwargs.get("limit", DEFAULT_LIMIT)
            )

            # Process results for agent consumption
            processed_results = self._process_patent_results(
                results, drug_name, "drug_name"
            )

            return {
                "success": True,
                "tool_name": "search_patents_by_drug_name",
                "query_parameters": {"drug_name": drug_name, **kwargs},
                "total_results": results.get("count", 0),
                "results": processed_results["patents"],
                "agent_summary": processed_results["summary"],
                "insights": processed_results["insights"],
                "recommendations": processed_results["recommendations"],
                "timestamp": datetime.utcnow().isoformat(),
            }

        except Exception as e:
            logger.error(f"Error searching patents by drug name: {str(e)}")
            return self._create_error_response(
                "search_patents_by_drug_name",
                str(e),
                {"drug_name": drug_name, **kwargs},
            )

    def search_patents_by_inventor(
        self, inventor_name: str, **kwargs
    ) -> Dict[str, Any]:
        """
        Search for patents by inventor name

        Args:
            inventor_name: Name of the inventor to search for
            **kwargs: Additional filters (limit)

        Returns:
            Dict containing search results and agent-friendly summary
        """
        try:
            logger.info(f"Searching patents for inventor: {inventor_name}")

            # Execute search
            results = self._execute_patent_search(
                inventor_name, kwargs.get("limit", DEFAULT_LIMIT)
            )

            # Process results for agent consumption
            processed_results = self._process_patent_results(
                results, inventor_name, "inventor"
            )

            return {
                "success": True,
                "tool_name": "search_patents_by_inventor",
                "query_parameters": {"inventor_name": inventor_name, **kwargs},
                "total_results": results.get("count", 0),
                "results": processed_results["patents"],
                "agent_summary": processed_results["summary"],
                "insights": processed_results["insights"],
                "recommendations": processed_results["recommendations"],
                "timestamp": datetime.utcnow().isoformat(),
            }

        except Exception as e:
            logger.error(f"Error searching patents by inventor: {str(e)}")
            return self._create_error_response(
                "search_patents_by_inventor",
                str(e),
                {"inventor_name": inventor_name, **kwargs},
            )

    def search_patents_by_assignee(
        self, assignee_name: str, **kwargs
    ) -> Dict[str, Any]:
        """
        Search for patents by assignee/company name

        Args:
            assignee_name: Name of the assignee to search for
            **kwargs: Additional filters (limit)

        Returns:
            Dict containing search results and agent-friendly summary
        """
        try:
            logger.info(f"Searching patents for assignee: {assignee_name}")

            # Execute search
            results = self._execute_patent_search(
                assignee_name, kwargs.get("limit", DEFAULT_LIMIT)
            )

            # Process results for agent consumption
            processed_results = self._process_patent_results(
                results, assignee_name, "assignee"
            )

            return {
                "success": True,
                "tool_name": "search_patents_by_assignee",
                "query_parameters": {"assignee_name": assignee_name, **kwargs},
                "total_results": results.get("count", 0),
                "results": processed_results["patents"],
                "agent_summary": processed_results["summary"],
                "insights": processed_results["insights"],
                "recommendations": processed_results["recommendations"],
                "timestamp": datetime.utcnow().isoformat(),
            }

        except Exception as e:
            logger.error(f"Error searching patents by assignee: {str(e)}")
            return self._create_error_response(
                "search_patents_by_assignee",
                str(e),
                {"assignee_name": assignee_name, **kwargs},
            )

    def search_patents_by_date_range(
        self, start_date: str, end_date: str, **kwargs
    ) -> Dict[str, Any]:
        """
        Search for patents by date range

        Args:
            start_date: Start date in YYYY-MM-DD format
            end_date: End date in YYYY-MM-DD format
            **kwargs: Additional filters (limit)

        Returns:
            Dict containing search results and agent-friendly summary
        """
        try:
            logger.info(f"Searching patents for date range: {start_date} to {end_date}")

            # Validate dates
            try:
                start_dt = datetime.strptime(start_date, "%Y-%m-%d")
                end_dt = datetime.strptime(end_date, "%Y-%m-%d")

                if start_dt > end_dt:
                    raise ValueError("Start date must be before end date")

            except ValueError as e:
                raise ValueError(f"Invalid date format or range: {str(e)}")

            # Execute search with date filter
            results = self._execute_patent_search_with_date_filter(
                start_date, end_date, kwargs.get("limit", DEFAULT_LIMIT)
            )

            # Process results for agent consumption
            processed_results = self._process_patent_results(
                results, f"{start_date} to {end_date}", "date_range"
            )

            return {
                "success": True,
                "tool_name": "search_patents_by_date_range",
                "query_parameters": {
                    "start_date": start_date,
                    "end_date": end_date,
                    **kwargs,
                },
                "total_results": results.get("count", 0),
                "results": processed_results["patents"],
                "agent_summary": processed_results["summary"],
                "insights": processed_results["insights"],
                "recommendations": processed_results["recommendations"],
                "timestamp": datetime.utcnow().isoformat(),
            }

        except Exception as e:
            logger.error(f"Error searching patents by date range: {str(e)}")
            return self._create_error_response(
                "search_patents_by_date_range",
                str(e),
                {"start_date": start_date, "end_date": end_date, **kwargs},
            )

    def uspto_search(self, search_query: str, **kwargs) -> Dict[str, Any]:
        """
        General USPTO patent search with flexible query terms

        Args:
            search_query: Search query string
            **kwargs: Additional filters (filing_days_in_past, limit)

        Returns:
            Dict containing search results and agent-friendly summary
        """
        try:
            logger.info(f"Executing general USPTO search: {search_query}")

            # Handle optional date filtering
            filing_days_in_past = kwargs.get("filing_days_in_past")
            limit = kwargs.get("limit", DEFAULT_LIMIT)

            if filing_days_in_past:
                # Execute search with date filter
                end_date = datetime.now().date()
                start_date = end_date - timedelta(days=int(filing_days_in_past))
                results = self._execute_patent_search_with_date_filter(
                    str(start_date), str(end_date), limit, search_query
                )
            else:
                # Execute regular search
                results = self._execute_patent_search(search_query, limit)

            # Process results for agent consumption
            processed_results = self._process_patent_results(
                results, search_query, "general"
            )

            return {
                "success": True,
                "tool_name": "uspto_search",
                "query_parameters": {"search_query": search_query, **kwargs},
                "total_results": results.get("count", 0),
                "results": processed_results["patents"],
                "agent_summary": processed_results["summary"],
                "insights": processed_results["insights"],
                "recommendations": processed_results["recommendations"],
                "timestamp": datetime.utcnow().isoformat(),
            }

        except Exception as e:
            logger.error(f"Error executing general USPTO search: {str(e)}")
            return self._create_error_response(
                "uspto_search", str(e), {"search_query": search_query, **kwargs}
            )

    def _execute_patent_search(
        self, query: str, limit: int = DEFAULT_LIMIT
    ) -> Dict[str, Any]:
        """Execute patent search against USPTO API"""

        if not self.api_key:
            raise Exception("No API key configured")

        # Validate limit
        if limit > MAX_LIMIT:
            limit = MAX_LIMIT

        # Format search query for USPTO API
        # Handle multi-word queries by quoting them
        formatted_query = query
        if " " in query and not (query.startswith('"') and query.endswith('"')):
            formatted_query = f'"{query}"'

        # Prepare request
        headers = {
            "X-API-KEY": self.api_key,
        }

        payload = {"q": formatted_query, "pagination": {"offset": 0, "limit": limit}}

        try:
            logger.info(f"Executing USPTO API request with query: {formatted_query}")

            # Add rate limiting
            rate_limiter.wait()

            response = self.session.post(
                self.base_url, json=payload, headers=headers, timeout=REQUEST_TIMEOUT
            )

            response.raise_for_status()

            results = response.json()
            logger.info(
                f"USPTO search successful, found {results.get('count', 0)} results"
            )

            return results

        except requests.exceptions.RequestException as e:
            logger.error(f"USPTO API request failed: {str(e)}")
            raise Exception(f"USPTO API request failed: {str(e)}")
        except Exception as e:
            logger.error(f"Patent search execution failed: {str(e)}")
            raise

    def _execute_patent_search_with_date_filter(
        self,
        start_date: str,
        end_date: str,
        limit: int = DEFAULT_LIMIT,
        query: str = "*",
    ) -> Dict[str, Any]:
        """Execute patent search with date range filter"""

        if not self.api_key:
            raise Exception("No API key configured")

        # Validate limit
        if limit > MAX_LIMIT:
            limit = MAX_LIMIT

        # Format search query
        formatted_query = query
        if " " in query and not (query.startswith('"') and query.endswith('"')):
            formatted_query = f'"{query}"'

        # Prepare request with date filter
        headers = {
            "X-API-KEY": self.api_key,
        }

        payload = {
            "q": formatted_query,
            "pagination": {"offset": 0, "limit": limit},
            "rangeFilters": [
                {
                    "field": "applicationMetaData.effectiveFilingDate",
                    "valueFrom": start_date,
                    "valueTo": end_date,
                }
            ],
        }

        try:
            logger.info(
                f"Executing USPTO API request with date filter: {start_date} to {end_date}"
            )

            # Add rate limiting
            rate_limiter.wait()

            response = self.session.post(
                self.base_url, json=payload, headers=headers, timeout=REQUEST_TIMEOUT
            )

            response.raise_for_status()

            results = response.json()
            logger.info(
                f"USPTO date range search successful, found {results.get('count', 0)} results"
            )

            return results

        except requests.exceptions.RequestException as e:
            logger.error(f"USPTO API request failed: {str(e)}")
            raise Exception(f"USPTO API request failed: {str(e)}")
        except Exception as e:
            logger.error(f"Patent search with date filter failed: {str(e)}")
            raise

    def _process_patent_results(
        self, results: Dict[str, Any], query: str, search_type: str
    ) -> Dict[str, Any]:
        """Process raw USPTO results into agent-friendly format"""

        if not results or results.get("count", 0) == 0:
            return {
                "patents": [],
                "summary": {
                    "total_patents": 0,
                    "message": f"No patents found for {search_type} search: {query}",
                },
                "insights": [
                    f"No patent data available for {search_type} search: {query}"
                ],
                "recommendations": [
                    "Try searching with alternative terms or broader criteria",
                    "Check spelling and try different variations of the search term",
                ],
            }

        # Process patent records
        processed_patents = []
        patent_bag = results.get("patentFileWrapperDataBag", [])

        for patent in patent_bag:
            app_metadata = patent.get("applicationMetaData", {})

            processed_patent = {
                "application_number": patent.get("applicationNumberText", ""),
                "title": app_metadata.get("inventionTitle", ""),
                "inventors": self._extract_inventors(
                    app_metadata.get("inventorBag", [])
                ),
                "assignees": self._extract_assignees(
                    app_metadata.get("applicantBag", [])
                ),
                "filing_date": app_metadata.get("effectiveFilingDate", ""),
                "status": app_metadata.get("applicationStatusDescriptionText", ""),
                "classification_codes": app_metadata.get("cpcClassificationBag", []),
                "relevance_score": self._calculate_relevance_score(app_metadata, query),
                "agent_insights": self._generate_patent_insights(
                    app_metadata, search_type
                ),
            }

            processed_patents.append(processed_patent)

        # Sort by relevance score
        processed_patents.sort(key=lambda x: x["relevance_score"], reverse=True)

        # Generate summary and insights
        summary = self._generate_patent_summary(processed_patents, query, search_type)
        insights = self._generate_patent_insights_list(
            processed_patents, query, search_type
        )
        recommendations = self._generate_patent_recommendations(
            processed_patents, query, search_type
        )

        return {
            "patents": processed_patents,
            "summary": summary,
            "insights": insights,
            "recommendations": recommendations,
        }

    def _extract_inventors(self, inventor_bag: List[Dict]) -> List[str]:
        """Extract inventor names from inventor bag"""
        inventors = []
        for inventor in inventor_bag:
            name = inventor.get("inventorNameText", "")
            if name:
                inventors.append(name)
        return inventors

    def _extract_assignees(self, applicant_bag: List[Dict]) -> List[str]:
        """Extract assignee names from applicant bag"""
        assignees = []
        for applicant in applicant_bag:
            name = applicant.get("applicantNameText", "")
            if name:
                assignees.append(name)
        return assignees

    def _calculate_relevance_score(self, metadata: Dict, query: str) -> float:
        """Calculate relevance score for patent based on query match"""
        score = 0.0
        query_lower = query.lower()

        # Title match (highest weight)
        title = metadata.get("inventionTitle", "").lower()
        if query_lower in title:
            score += 5.0

        # Classification codes match
        classifications = metadata.get("cpcClassificationBag", [])
        for classification in classifications:
            if any(term in classification.lower() for term in query_lower.split()):
                score += 1.0

        # Recent filing date bonus
        filing_date = metadata.get("effectiveFilingDate", "")
        if filing_date:
            try:
                filing_dt = datetime.strptime(filing_date, "%Y-%m-%d")
                days_old = (datetime.now() - filing_dt).days
                if days_old < 365:  # Less than 1 year old
                    score += 2.0
                elif days_old < 1825:  # Less than 5 years old
                    score += 1.0
            except Exception:
                pass

        return min(score, 10.0)  # Cap at 10.0

    def _generate_patent_insights(
        self, metadata: Dict, search_type: str
    ) -> Dict[str, Any]:
        """Generate insights for individual patent"""
        return {
            "technology_area": self._classify_technology_area(
                metadata.get("cpcClassificationBag", [])
            ),
            "innovation_level": self._assess_innovation_level(metadata),
            "commercial_potential": self._assess_commercial_potential(metadata),
        }

    def _classify_technology_area(self, classifications: List[str]) -> str:
        """Classify technology area based on CPC codes"""
        if not classifications:
            return "Unknown"

        # Map common pharmaceutical CPC codes
        pharma_codes = {
            "A61K": "Pharmaceutical Preparations",
            "A61P": "Therapeutic Activity",
            "C07": "Organic Chemistry",
            "C12": "Biotechnology",
            "G01N": "Diagnostic Methods",
        }

        for classification in classifications:
            for code, area in pharma_codes.items():
                if classification.startswith(code):
                    return area

        return "Other Technology"

    def _assess_innovation_level(self, metadata: Dict) -> str:
        """Assess innovation level of patent"""
        # Simple heuristic based on available data
        title = metadata.get("inventionTitle", "").lower()

        breakthrough_terms = ["novel", "new", "improved", "enhanced", "breakthrough"]
        if any(term in title for term in breakthrough_terms):
            return "Significant"

        return "Standard"

    def _assess_commercial_potential(self, metadata: Dict) -> str:
        """Assess commercial potential of patent"""
        # Simple heuristic based on assignee and technology area
        assignees = metadata.get("applicantBag", [])

        for assignee in assignees:
            name = assignee.get("applicantNameText", "").lower()
            if any(
                company in name
                for company in [
                    "inc",
                    "corp",
                    "ltd",
                    "llc",
                    "pharmaceutical",
                    "biotech",
                ]
            ):
                return "High"

        return "Medium"

    def _generate_patent_summary(
        self, patents: List[Dict], query: str, search_type: str
    ) -> Dict[str, Any]:
        """Generate summary of patent search results"""
        total_patents = len(patents)

        if total_patents == 0:
            return {
                "total_patents": 0,
                "message": f"No patents found for {search_type} search: {query}",
            }

        # Analyze technology areas
        tech_areas = {}
        for patent in patents:
            tech_area = patent["agent_insights"]["technology_area"]
            tech_areas[tech_area] = tech_areas.get(tech_area, 0) + 1

        # Find most common assignees
        assignee_counts = {}
        for patent in patents:
            for assignee in patent["assignees"]:
                assignee_counts[assignee] = assignee_counts.get(assignee, 0) + 1

        top_assignees = sorted(
            assignee_counts.items(), key=lambda x: x[1], reverse=True
        )[:3]

        return {
            "total_patents": total_patents,
            "search_query": query,
            "search_type": search_type,
            "top_technology_areas": list(tech_areas.keys())[:3],
            "top_assignees": [assignee[0] for assignee in top_assignees],
            "average_relevance_score": sum(p["relevance_score"] for p in patents)
            / total_patents
            if patents
            else 0,
        }

    def _generate_patent_insights_list(
        self, patents: List[Dict], query: str, search_type: str
    ) -> List[str]:
        """Generate insights list from patent search results"""
        insights = []

        total_patents = len(patents)

        if total_patents == 0:
            insights.append(f"No patents found for {search_type} search: {query}")
            return insights

        insights.append(
            f"Found {total_patents} patents for {search_type} search: {query}"
        )

        # Technology area insights
        tech_areas = {}
        for patent in patents:
            tech_area = patent["agent_insights"]["technology_area"]
            tech_areas[tech_area] = tech_areas.get(tech_area, 0) + 1

        if tech_areas:
            top_tech = max(tech_areas.items(), key=lambda x: x[1])
            insights.append(
                f"Most common technology area: {top_tech[0]} ({top_tech[1]} patents)"
            )

        # Recent activity
        recent_patents = [
            p
            for p in patents
            if "2024" in p.get("filing_date", "") or "2023" in p.get("filing_date", "")
        ]
        if recent_patents:
            insights.append(f"Found {len(recent_patents)} recent patents (2023-2024)")

        # High relevance patents
        high_relevance = [p for p in patents if p["relevance_score"] >= 7.0]
        if high_relevance:
            insights.append(f"Identified {len(high_relevance)} highly relevant patents")

        return insights

    def _generate_patent_recommendations(
        self, patents: List[Dict], query: str, search_type: str
    ) -> List[str]:
        """Generate actionable recommendations from patent search results"""
        recommendations = []

        total_patents = len(patents)

        if total_patents == 0:
            recommendations.extend(
                [
                    "Try searching with alternative terms or broader criteria",
                    "Check spelling and try different variations of the search term",
                    "Consider searching by assignee or inventor names if known",
                ]
            )
            return recommendations

        # Analysis-based recommendations
        recommendations.append(
            "Review the most relevant patents for competitive intelligence"
        )

        # Technology area recommendations
        tech_areas = {}
        for patent in patents:
            tech_area = patent["agent_insights"]["technology_area"]
            tech_areas[tech_area] = tech_areas.get(tech_area, 0) + 1

        if len(tech_areas) > 1:
            recommendations.append(
                "Consider focusing on specific technology areas for deeper analysis"
            )

        # Assignee recommendations
        assignees = set()
        for patent in patents:
            assignees.update(patent["assignees"])

        if len(assignees) > 3:
            recommendations.append(
                "Analyze key players and their patent portfolios for competitive positioning"
            )

        # Recent activity recommendations
        recent_patents = [
            p
            for p in patents
            if "2024" in p.get("filing_date", "") or "2023" in p.get("filing_date", "")
        ]
        if recent_patents:
            recommendations.append(
                "Monitor recent patent activity for emerging trends and opportunities"
            )

        recommendations.append(
            "Consider cross-referencing with FDA approvals and clinical trial data"
        )

        return recommendations

    def _create_error_response(
        self,
        tool_name: str,
        error_message: str,
        query_parameters: Dict[str, Any] = None,
    ) -> Dict[str, Any]:
        """Create standardized error response with contextual suggestions"""

        # Categorize error and provide specific suggestions
        suggestions = []
        error_category = "UNKNOWN_ERROR"

        error_lower = error_message.lower()

        if "api key" in error_lower or "authentication" in error_lower:
            error_category = "AUTHENTICATION_ERROR"
            suggestions = [
                "Check that USPTO API key is properly configured in config.json",
                "Verify API key is valid and not expired",
                "Ensure API key has proper permissions for patent search",
            ]
        elif "timeout" in error_lower or "connection" in error_lower:
            error_category = "CONNECTION_ERROR"
            suggestions = [
                "Check internet connectivity",
                "Retry the request after a brief delay",
                "Verify USPTO API service is available",
            ]
        elif "rate limit" in error_lower or "429" in error_lower:
            error_category = "RATE_LIMITED"
            suggestions = [
                "Wait a moment and retry the request",
                "Reduce the frequency of queries",
                "Consider implementing exponential backoff",
            ]
        elif "invalid" in error_lower or "bad request" in error_lower:
            error_category = "INVALID_PARAMETERS"
            suggestions = [
                "Check parameter format and values",
                "Verify search terms are properly formatted",
                "Ensure date formats are correct (YYYY-MM-DD)",
            ]
        else:
            suggestions = [
                "Check search parameters and try again",
                "Verify USPTO API service is available",
                "Try with simpler search terms",
                "Contact support if the issue persists",
            ]

        return {
            "success": False,
            "tool_name": tool_name,
            "error": error_message,
            "error_category": error_category,
            "suggestions": suggestions,
            "query_parameters": query_parameters or {},
            "health_status": self._health_status,
            "timestamp": datetime.utcnow().isoformat(),
        }


# Initialize the tool globally for reuse across invocations
uspto_tool = None


def get_uspto_tool():
    """Get or create USPTO tool instance with proper error handling"""
    global uspto_tool
    if uspto_tool is None:
        try:
            uspto_tool = USPTOSearchTool()
            logger.info("USPTO tool initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize USPTO tool: {str(e)}")
            raise
    return uspto_tool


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

        # Get USPTO tool instance
        try:
            tool_instance = get_uspto_tool()
        except Exception as e:
            logger.error(f"Failed to get USPTO tool instance: {str(e)}")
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

    # Tool 1: search_patents_by_drug_name - has drug_name parameter
    if "drug_name" in event_keys:
        return "search_patents_by_drug_name"

    # Tool 2: search_patents_by_inventor - has inventor_name parameter
    if "inventor_name" in event_keys:
        return "search_patents_by_inventor"

    # Tool 3: search_patents_by_assignee - has assignee_name parameter
    if "assignee_name" in event_keys:
        return "search_patents_by_assignee"

    # Tool 4: search_patents_by_date_range - has start_date and end_date parameters
    if "start_date" in event_keys and "end_date" in event_keys:
        return "search_patents_by_date_range"

    # Tool 5: uspto_search - has search_query parameter
    if "search_query" in event_keys:
        return "uspto_search"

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
    tool_name: str, parameters: Dict[str, Any], tool_instance: USPTOSearchTool
) -> Dict[str, Any]:
    """
    Route tool calls to the appropriate USPTO search function

    Args:
        tool_name: Name of the tool to invoke
        parameters: Parameters for the tool
        tool_instance: USPTOSearchTool instance

    Returns:
        Dict: Tool execution result
    """
    # Normalize tool name (remove prefixes that might be added by AgentCore)
    normalized_tool_name = tool_name.replace("USPTOSearchTool___", "").replace(
        "USPTOSearchTool_", ""
    )

    logger.info(
        f"Routing tool call: {normalized_tool_name} with parameters: {parameters}"
    )

    try:
        if normalized_tool_name == "search_patents_by_drug_name":
            drug_name = parameters.get("drug_name", "")
            if not drug_name:
                raise ValueError("drug_name parameter is required")
            # Remove drug_name from parameters to avoid duplicate argument
            kwargs = {k: v for k, v in parameters.items() if k != "drug_name"}
            return tool_instance.search_patents_by_drug_name(drug_name, **kwargs)

        elif normalized_tool_name == "search_patents_by_inventor":
            inventor_name = parameters.get("inventor_name", "")
            if not inventor_name:
                raise ValueError("inventor_name parameter is required")
            # Remove inventor_name from parameters to avoid duplicate argument
            kwargs = {k: v for k, v in parameters.items() if k != "inventor_name"}
            return tool_instance.search_patents_by_inventor(inventor_name, **kwargs)

        elif normalized_tool_name == "search_patents_by_assignee":
            assignee_name = parameters.get("assignee_name", "")
            if not assignee_name:
                raise ValueError("assignee_name parameter is required")
            # Remove assignee_name from parameters to avoid duplicate argument
            kwargs = {k: v for k, v in parameters.items() if k != "assignee_name"}
            return tool_instance.search_patents_by_assignee(assignee_name, **kwargs)

        elif normalized_tool_name == "search_patents_by_date_range":
            start_date = parameters.get("start_date", "")
            end_date = parameters.get("end_date", "")
            if not start_date or not end_date:
                raise ValueError("start_date and end_date parameters are required")
            # Remove date parameters from kwargs to avoid duplicate arguments
            kwargs = {
                k: v
                for k, v in parameters.items()
                if k not in ["start_date", "end_date"]
            }
            return tool_instance.search_patents_by_date_range(
                start_date, end_date, **kwargs
            )

        elif normalized_tool_name == "uspto_search":
            search_query = parameters.get("search_query", "")
            if not search_query:
                raise ValueError("search_query parameter is required")
            # Remove search_query from parameters to avoid duplicate argument
            kwargs = {k: v for k, v in parameters.items() if k != "search_query"}
            return tool_instance.uspto_search(search_query, **kwargs)

        elif normalized_tool_name == "health_check":
            return tool_instance.health_check()

        else:
            return {
                "success": False,
                "error": f"Unknown tool: {normalized_tool_name}",
                "available_tools": [
                    "search_patents_by_drug_name",
                    "search_patents_by_inventor",
                    "search_patents_by_assignee",
                    "search_patents_by_date_range",
                    "uspto_search",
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
