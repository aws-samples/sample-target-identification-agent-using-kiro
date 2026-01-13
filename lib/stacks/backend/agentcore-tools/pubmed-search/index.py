"""
Optimized PubMed Search Tool for Amazon Bedrock Agentcore Gateway
"""

import json
import os
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
import logging
import defusedxml.ElementTree as ET

import requests

# Configure logging
logger = logging.getLogger()
logger.setLevel(
    getattr(logging, os.environ.get("LOG_LEVEL", "INFO").upper(), logging.INFO)
)

if not logger.handlers:
    handler = logging.StreamHandler()
    formatter = logging.Formatter(
        "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )
    handler.setFormatter(formatter)
    logger.addHandler(handler)

# PubMed API Configuration
PUBMED_BASE_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
ESEARCH_URL = f"{PUBMED_BASE_URL}/esearch.fcgi"
EFETCH_URL = f"{PUBMED_BASE_URL}/efetch.fcgi"

REQUEST_TIMEOUT = int(os.environ.get("REQUEST_TIMEOUT", "30"))
MAX_RETRIES = int(os.environ.get("MAX_RETRIES", "3"))
MAX_LIMIT = 100


class PubMedSearchTool:
    """Optimized PubMed Literature Search Tool"""

    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": "Target-ID-Platform-Agentcore/1.0",
                "Accept": "application/xml",
            }
        )

        # Configure retry strategy
        from requests.adapters import HTTPAdapter
        from urllib3.util.retry import Retry

        retry_strategy = Retry(
            total=MAX_RETRIES,
            backoff_factor=1,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["GET"],
        )
        adapter = HTTPAdapter(max_retries=retry_strategy)
        self.session.mount("http://", adapter)
        self.session.mount("https://", adapter)

    def search_literature_by_topic(
        self, topic: str, limit: int = 10, years_back: int = 5
    ) -> Dict[str, Any]:
        """Search PubMed literature by research topic"""
        return self._unified_search(
            base_query=f'"{topic}"[Title/Abstract]',
            search_type="topic",
            search_term=topic,
            limit=limit,
            years_back=years_back,
        )

    def search_drug_literature(
        self, drug_name: str, limit: int = 20, focus_areas: List[str] = None
    ) -> Dict[str, Any]:
        """Search for drug literature"""
        base_query = f'"{drug_name}"[Title/Abstract]'
        if focus_areas:
            focus_terms = " OR ".join(
                [f'"{area}"[Title/Abstract]' for area in focus_areas]
            )
            base_query = f"({base_query}) AND ({focus_terms})"

        return self._unified_search(
            base_query=base_query,
            search_type="drug",
            search_term=drug_name,
            limit=limit,
            years_back=10,
            extra_data={"focus_areas": focus_areas or []},
        )

    def search_biomarker_literature(
        self, biomarker: str, disease_context: str = None, limit: int = 15
    ) -> Dict[str, Any]:
        """Search for biomarker literature"""
        base_query = f'"{biomarker}"[Title/Abstract] AND ("biomarker"[Title/Abstract] OR "marker"[Title/Abstract])'
        if disease_context:
            base_query = f'({base_query}) AND ("{disease_context}"[Title/Abstract])'

        return self._unified_search(
            base_query=base_query,
            search_type="biomarker",
            search_term=biomarker,
            limit=limit,
            years_back=7,
            extra_data={"disease_context": disease_context},
        )

    def search_clinical_trials_literature(
        self, intervention: str, condition: str = None, limit: int = 25
    ) -> Dict[str, Any]:
        """Search for clinical trial literature"""
        trial_terms = [
            "clinical trial[Publication Type]",
            "randomized controlled trial[Publication Type]",
            "systematic review[Publication Type]",
            "meta-analysis[Publication Type]",
        ]
        base_query = (
            f'"{intervention}"[Title/Abstract] AND ({" OR ".join(trial_terms)})'
        )
        if condition:
            base_query = f'({base_query}) AND ("{condition}"[Title/Abstract])'

        return self._unified_search(
            base_query=base_query,
            search_type="clinical_trials",
            search_term=intervention,
            limit=limit,
            years_back=8,
            extra_data={"condition": condition},
        )

    def _unified_search(
        self,
        base_query: str,
        search_type: str,
        search_term: str,
        limit: int,
        years_back: int,
        extra_data: Dict = None,
    ) -> Dict[str, Any]:
        """Unified search method for all PubMed searches"""
        try:
            limit = min(limit, MAX_LIMIT)

            # Add date filter
            end_date = datetime.now()
            start_date = end_date - timedelta(days=years_back * 365)
            date_filter = f"({start_date.strftime('%Y/%m/%d')}[PDAT]:{end_date.strftime('%Y/%m/%d')}[PDAT])"
            search_query = f"({base_query}) AND {date_filter}"

            # Search for PMIDs
            pmids = self._search_pubmed(search_query, limit)
            if not pmids:
                return self._create_no_results_response(
                    search_type, search_term, extra_data
                )

            # Fetch and process articles
            articles = self._fetch_article_details(pmids)
            processed_articles = self._process_articles(articles, search_term)

            # Create response
            response = {
                "success": True,
                search_type.replace("_", " ")
                .title()
                .replace(" ", "_")
                .lower(): search_term,
                "search_query": search_query,
                "total_results": len(processed_articles),
                "articles": processed_articles,
                "timestamp": datetime.utcnow().isoformat(),
            }

            # Add extra data if provided
            if extra_data:
                response.update(extra_data)

            # Add simplified analysis
            if search_type in ["drug", "biomarker", "clinical_trials"]:
                response[f"{search_type}_analysis"] = self._simple_analysis(
                    processed_articles
                )

            return response

        except Exception as e:
            logger.error(f"PubMed {search_type} search failed: {str(e)}")
            return {
                "success": False,
                "error": f"{search_type.title()} search failed: {str(e)}",
                search_type.replace("_", " ")
                .title()
                .replace(" ", "_")
                .lower(): search_term,
            }

    def _create_no_results_response(
        self, search_type: str, search_term: str, extra_data: Dict = None
    ) -> Dict[str, Any]:
        """Create standardized no results response"""
        response = {
            "success": False,
            "message": f"No {search_type} literature found for: {search_term}",
            search_type.replace("_", " ")
            .title()
            .replace(" ", "_")
            .lower(): search_term,
        }
        if extra_data:
            response.update(extra_data)
        return response

    def _search_pubmed(self, query: str, limit: int) -> List[str]:
        """Search PubMed and return PMIDs"""
        try:
            params = {
                "db": "pubmed",
                "term": query,
                "retmax": limit,
                "retmode": "xml",
                "sort": "relevance",
                "tool": "target-id-platform",
                "email": "research@example.com",
            }

            response = self.session.get(
                ESEARCH_URL, params=params, timeout=REQUEST_TIMEOUT
            )
            response.raise_for_status()

            root = ET.fromstring(response.content)
            pmids = [id_elem.text for id_elem in root.findall(".//Id")]

            logger.info(f"Found {len(pmids)} PMIDs")
            return pmids

        except Exception as e:
            logger.error(f"PubMed search failed: {str(e)}")
            return []

    def _fetch_article_details(self, pmids: List[str]) -> List[Dict[str, Any]]:
        """Fetch article details for PMIDs"""
        if not pmids:
            return []

        try:
            params = {
                "db": "pubmed",
                "id": ",".join(pmids),
                "retmode": "xml",
                "rettype": "abstract",
                "tool": "target-id-platform",
                "email": "research@example.com",
            }

            response = self.session.get(
                EFETCH_URL, params=params, timeout=REQUEST_TIMEOUT
            )
            response.raise_for_status()

            root = ET.fromstring(response.content)
            articles = []

            for article_elem in root.findall(".//PubmedArticle"):
                article = self._parse_article_xml(article_elem)
                if article:
                    articles.append(article)

            return articles

        except Exception as e:
            logger.error(f"Failed to fetch article details: {str(e)}")
            return []

    def _parse_article_xml(self, article_elem) -> Optional[Dict[str, Any]]:
        """Parse article XML with safe extraction"""
        try:
            # Extract PMID
            pmid_elem = article_elem.find(".//PMID")
            pmid = pmid_elem.text if pmid_elem is not None else None

            article_elem_inner = article_elem.find(".//Article")
            if article_elem_inner is None:
                return None

            # Safe text extraction helper
            def safe_text(elem, default=""):
                return (
                    elem.text if elem is not None and elem.text is not None else default
                )

            # Extract basic info
            title_elem = article_elem_inner.find(".//ArticleTitle")
            title = safe_text(title_elem, "No title available")

            abstract_elem = article_elem_inner.find(".//Abstract/AbstractText")
            abstract = safe_text(abstract_elem, "No abstract available")

            # Extract authors (limit to 3)
            authors = []
            for author_elem in article_elem_inner.findall(".//Author")[:3]:
                lastname_elem = author_elem.find(".//LastName")
                forename_elem = author_elem.find(".//ForeName")
                if lastname_elem is not None:
                    lastname = safe_text(lastname_elem)
                    forename = safe_text(forename_elem)
                    authors.append(f"{forename} {lastname}".strip())

            # Extract journal and date
            journal_elem = article_elem_inner.find(".//Journal/Title")
            journal = safe_text(journal_elem, "Unknown journal")

            pub_date_elem = article_elem_inner.find(".//PubDate")
            pub_year = None
            if pub_date_elem is not None:
                year_elem = pub_date_elem.find(".//Year")
                pub_year = safe_text(year_elem) if year_elem is not None else None

            # Extract keywords (limit to 5)
            keywords = []
            for keyword_elem in article_elem.findall(".//Keyword")[:5]:
                if keyword_elem.text:
                    keywords.append(keyword_elem.text)

            return {
                "pmid": pmid,
                "title": title,
                "abstract": abstract,
                "authors": authors,
                "journal": journal,
                "publication_year": pub_year,
                "keywords": keywords,
                "pubmed_url": f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/"
                if pmid
                else None,
            }

        except Exception as e:
            logger.error(f"Failed to parse article XML: {str(e)}")
            return None

    def _process_articles(
        self, articles: List[Dict[str, Any]], search_term: str
    ) -> List[Dict[str, Any]]:
        """Process articles with simplified agent summary"""
        processed_articles = []

        for article in articles:
            # Calculate simple relevance score
            relevance_score = self._calculate_relevance_score(article, search_term)

            # Classify research type
            research_type = self._classify_research_type(article)

            # Assess publication recency
            pub_year = article.get("publication_year")
            recency = "Unknown"
            if pub_year:
                try:
                    year_diff = datetime.now().year - int(pub_year)
                    if year_diff <= 1:
                        recency = "Very Recent"
                    elif year_diff <= 3:
                        recency = "Recent"
                    elif year_diff <= 5:
                        recency = "Moderately Recent"
                    else:
                        recency = "Older"
                except (ValueError, TypeError):
                    pass

            processed_article = {
                **article,
                "agent_summary": {
                    "relevance_score": relevance_score,
                    "research_type": research_type,
                    "publication_recency": recency,
                    "clinical_relevance": "Moderate",  # Simplified
                    "key_findings": ["Analysis available in full abstract"],
                },
            }

            processed_articles.append(processed_article)

        # Sort by relevance
        processed_articles.sort(
            key=lambda x: x["agent_summary"]["relevance_score"], reverse=True
        )
        return processed_articles

    def _calculate_relevance_score(
        self, article: Dict[str, Any], search_term: str
    ) -> float:
        """Calculate simplified relevance score"""
        if not search_term:
            return 0.0

        score = 0.0
        search_term_lower = search_term.lower()

        # Title relevance
        title = (article.get("title") or "").lower()
        if search_term_lower in title:
            score += 3.0

        # Abstract relevance
        abstract = (article.get("abstract") or "").lower()
        if search_term_lower in abstract:
            score += 2.0

        # Keyword relevance
        keywords = [kw.lower() for kw in article.get("keywords", []) if kw is not None]
        if any(search_term_lower in kw for kw in keywords):
            score += 1.5

        # Recency bonus
        pub_year = article.get("publication_year")
        if pub_year:
            try:
                year_diff = datetime.now().year - int(pub_year)
                if year_diff <= 2:
                    score += 1.0
                elif year_diff <= 5:
                    score += 0.5
            except (ValueError, TypeError):
                pass

        return round(score, 2)

    def _classify_research_type(self, article: Dict[str, Any]) -> str:
        """Simplified research type classification"""
        title = (article.get("title") or "").lower()
        abstract = (article.get("abstract") or "").lower()
        text_content = f"{title} {abstract}"

        if any(
            term in text_content for term in ["clinical trial", "randomized", "rct"]
        ):
            return "Clinical Trial"
        elif any(
            term in text_content for term in ["meta-analysis", "systematic review"]
        ):
            return "Meta-Analysis/Review"
        elif any(term in text_content for term in ["in vitro", "cell culture"]):
            return "In Vitro Study"
        elif any(term in text_content for term in ["animal model", "mouse", "rat"]):
            return "Animal Study"
        else:
            return "Basic Research"

    def _simple_analysis(self, articles: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Simplified analysis for all search types"""
        analysis = {
            "research_trends": {},
            "total_articles": len(articles),
            "recent_articles": 0,
        }

        for article in articles:
            # Count research types
            research_type = article.get("agent_summary", {}).get(
                "research_type", "Unknown"
            )
            analysis["research_trends"][research_type] = (
                analysis["research_trends"].get(research_type, 0) + 1
            )

            # Count recent articles
            if article.get("agent_summary", {}).get("publication_recency") in [
                "Very Recent",
                "Recent",
            ]:
                analysis["recent_articles"] += 1

        return analysis


# Global instance
pubmed_tool = PubMedSearchTool()


def handler(event, context):
    """
    AWS Lambda handler for PubMed search tool
    Supports multiple event formats:
    1. Direct arguments from AgentCore Gateway (most common)
    2. Bedrock Agent format
    3. MCP Gateway format
    4. MCP Protocol format

    Args:
        event: Lambda event containing tool invocation details
        context: Lambda context object

    Returns:
        Formatted response for Agentcore Gateway
    """
    logger.info(f"Lambda function invoked with event: {json.dumps(event, default=str)}")

    # Detect event format and extract details
    function = ""
    parameters = {}
    agent = ""
    action_group = "pubmed-target"

    # Check for direct argument format (AgentCore Gateway)
    if any(
        key in event
        for key in [
            "topic",
            "drug_name",
            "biomarker",
            "intervention",
            "limit",
            "years_back",
            "focus_areas",
            "disease_context",
            "condition",
        ]
    ):
        # Direct arguments format - infer tool from parameters
        tool_name = infer_tool_from_parameters(event)
        if tool_name:
            function = tool_name.replace("PubMedSearchTool___", "").replace(
                "PubMedSearchTool_", ""
            )
            parameters = event.copy()
            agent = "agentcore-gateway"
            logger.info(f"Detected direct arguments format ({function})")
        else:
            logger.error(
                f"Could not infer tool from direct arguments: {list(event.keys())}"
            )
            return create_bedrock_error_response(
                f"Could not infer tool from parameters: {list(event.keys())}", event
            )

    elif "tool_name" in event:
        # MCP Gateway format
        tool_name = event.get("tool_name", "")
        parameters = event.get("parameters", {})
        agent = "mcp-gateway"
        action_group = "pubmed-target"
        function = tool_name.replace("PubMedSearchTool___", "").replace(
            "PubMedSearchTool_", ""
        )
        logger.info("Detected MCP Gateway format")

    elif "function" in event or "actionGroup" in event:
        # Bedrock Agent format
        agent = event.get("agent", "")
        action_group = event.get("actionGroup", "pubmed-target")
        function = event.get("function", "")
        parameter_list = event.get("parameters", [])

        # Convert parameter list to dictionary
        parameters = {
            param["name"]: param["value"]
            for param in parameter_list
            if "name" in param and "value" in param
        }
        logger.info("Detected Bedrock Agent format")

    elif "method" in event:
        # MCP protocol format
        method = event.get("method", "")
        if "tools/call" in method:
            params = event.get("params", {})
            function = params.get("name", "").replace("pubmed-target___", "")
            parameters = params.get("arguments", {})
            action_group = "pubmed-target"
            agent = "mcp-gateway"
            logger.info(f"Extracted from MCP method call: function={function}")

    else:
        logger.info("Unknown event format, attempting to parse...")
        logger.info(f"Event keys: {list(event.keys())}")
        # Fallback to original logic
        tool_name = infer_tool_from_parameters(event)
        if tool_name:
            function = tool_name.replace("PubMedSearchTool___", "").replace(
                "PubMedSearchTool_", ""
            )
            parameters = event.copy()
            agent = "unknown"
        else:
            return create_bedrock_error_response(
                f"Could not infer tool from parameters: {list(event.keys())}", event
            )

    logger.info("Final extracted values:")
    logger.info(f"  Agent: {agent}")
    logger.info(f"  Action Group: {action_group}")
    logger.info(f"  Function: {function}")
    logger.info(f"  Parameters: {json.dumps(parameters, default=str)}")

    try:
        # Route the tool call
        result = route_tool_call(function, parameters)

        # Return Bedrock Agent format response
        return create_bedrock_success_response(result, action_group, function)

    except Exception as e:
        logger.error(f"Handler error: {str(e)}", exc_info=True)
        return create_bedrock_error_response(str(e), event)


def infer_tool_from_parameters(event: Dict[str, Any]) -> Optional[str]:
    """Infer tool name from parameters"""
    event_keys = set(event.keys())

    if "topic" in event_keys:
        return "search_literature_by_topic"
    elif "drug_name" in event_keys:
        return "search_drug_literature"
    elif "biomarker" in event_keys:
        return "search_biomarker_literature"
    elif "intervention" in event_keys:
        return "search_clinical_trials_literature"

    return None


def route_tool_call(tool_name: str, parameters: Dict[str, Any]) -> Dict[str, Any]:
    """Route tool calls to appropriate methods"""
    # Normalize tool name - handle both full names and short names
    normalized_tool_name = tool_name.replace("PubMedSearchTool___", "").replace(
        "PubMedSearchTool_", ""
    )

    logger.info(
        f"Routing tool call: {normalized_tool_name} with parameters: {json.dumps(parameters, default=str)}"
    )

    try:
        if normalized_tool_name == "search_literature_by_topic":
            topic = (parameters.get("topic") or "").strip()
            if not topic:
                return {
                    "success": False,
                    "error": "Topic parameter is required",
                    "topic": topic,
                }
            return pubmed_tool.search_literature_by_topic(
                topic=topic,
                limit=int(parameters.get("limit", 10)),
                years_back=int(parameters.get("years_back", 5)),
            )

        elif normalized_tool_name == "search_drug_literature":
            drug_name = (parameters.get("drug_name") or "").strip()
            if not drug_name:
                return {
                    "success": False,
                    "error": "Drug name parameter is required",
                    "drug_name": drug_name,
                }
            focus_areas = parameters.get("focus_areas", [])
            if isinstance(focus_areas, str):
                focus_areas = [area.strip() for area in focus_areas.split(",")]
            return pubmed_tool.search_drug_literature(
                drug_name=drug_name,
                limit=int(parameters.get("limit", 20)),
                focus_areas=focus_areas if focus_areas else None,
            )

        elif normalized_tool_name == "search_biomarker_literature":
            biomarker = (parameters.get("biomarker") or "").strip()
            if not biomarker:
                return {
                    "success": False,
                    "error": "Biomarker parameter is required",
                    "biomarker": biomarker,
                }
            return pubmed_tool.search_biomarker_literature(
                biomarker=biomarker,
                disease_context=parameters.get("disease_context"),
                limit=int(parameters.get("limit", 15)),
            )

        elif normalized_tool_name == "search_clinical_trials_literature":
            intervention = (parameters.get("intervention") or "").strip()
            if not intervention:
                return {
                    "success": False,
                    "error": "Intervention parameter is required",
                    "intervention": intervention,
                }
            return pubmed_tool.search_clinical_trials_literature(
                intervention=intervention,
                condition=parameters.get("condition"),
                limit=int(parameters.get("limit", 25)),
            )
        else:
            return {
                "success": False,
                "error": f"Unknown tool: {normalized_tool_name}. Available tools: search_literature_by_topic, search_drug_literature, search_biomarker_literature, search_clinical_trials_literature",
            }

    except Exception as e:
        logger.error(
            f"Error in route_tool_call for {normalized_tool_name}: {str(e)}",
            exc_info=True,
        )
        return {"success": False, "error": str(e)}


def create_success_response(
    result: Dict[str, Any], original_event: Dict[str, Any]
) -> Dict[str, Any]:
    """Create success response (legacy HTTP format for backward compatibility)"""
    return {
        "statusCode": 200,
        "body": json.dumps(result, default=str),
        "headers": {"Content-Type": "application/json"},
    }


def create_error_response(
    error_message: str, original_event: Dict[str, Any]
) -> Dict[str, Any]:
    """Create error response (legacy HTTP format for backward compatibility)"""
    return {
        "statusCode": 500,
        "body": json.dumps(
            {
                "success": False,
                "error": error_message,
                "timestamp": datetime.utcnow().isoformat(),
            }
        ),
        "headers": {"Content-Type": "application/json"},
    }


def create_bedrock_success_response(
    result: Dict[str, Any], action_group: str, function: str
) -> Dict[str, Any]:
    """Create Bedrock Agent format success response"""
    # Format the result for display
    if result.get("success"):
        if "articles" in result:
            # Format articles for better readability
            articles = result["articles"]
            formatted_results = json.dumps(articles, indent=2)
            response_text = (
                f"Here are the PubMed search results:\n\n{formatted_results}"
            )
        else:
            # Handle other result types
            formatted_results = json.dumps(result, indent=2, default=str)
            response_text = f"PubMed search completed:\n\n{formatted_results}"
    else:
        # Handle error results
        error_msg = result.get("error", "Unknown error occurred")
        response_text = f"PubMed search failed: {error_msg}"

    return {
        "messageVersion": "1.0",
        "response": {
            "actionGroup": action_group,
            "function": function,
            "functionResponse": {"responseBody": {"TEXT": {"body": response_text}}},
        },
        "sessionAttributes": {},
        "promptSessionAttributes": {},
    }


def create_bedrock_error_response(
    error_msg: str, event: Dict[str, Any]
) -> Dict[str, Any]:
    """Create Bedrock Agent format error response"""
    return {
        "messageVersion": "1.0",
        "response": {
            "actionGroup": "pubmed-target",
            "function": "error",
            "functionResponse": {
                "responseBody": {
                    "TEXT": {
                        "body": f"PubMed search error: {error_msg}\n\nEvent keys: {list(event.keys()) if event else []}"
                    }
                }
            },
        },
        "sessionAttributes": {},
        "promptSessionAttributes": {},
    }
