"""
FDA Drug Search Tool for Amazon Bedrock Agentcore Gateway

This Lambda function implements FDA drug search tools that are exposed through
an Agentcore Gateway as MCP (Model Context Protocol) tools.

The function handles tool invocations from agents and returns structured responses
that agents can use for drug discovery and safety assessment workflows.
"""

import json
import os
from typing import Dict, List, Optional, Any
from datetime import datetime
import logging

import requests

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

# FDA API Configuration - Use environment variables for flexibility
FDA_BASE_URL = os.environ.get(
    "FDA_API_BASE_URL", "https://api.fda.gov/drug/drugsfda.json"
)
DEFAULT_LIMIT = 10
MAX_LIMIT = 100

# Request timeout configuration
REQUEST_TIMEOUT = int(os.environ.get("REQUEST_TIMEOUT", "30"))
MAX_RETRIES = int(os.environ.get("MAX_RETRIES", "3"))


class FDADrugSearchTool:
    """FDA Drug Search Tool for Agentcore Gateway"""

    def __init__(self):
        self.base_url = FDA_BASE_URL
        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": "Target-ID-Platform-Agentcore/1.0",
                "Accept": "application/json",
                "Accept-Encoding": "gzip, deflate",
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

    def search_drugs_by_name(self, drug_name: str, limit: int = 10) -> Dict[str, Any]:
        """
        Search for drugs by brand name, generic name, or active ingredient

        Args:
            drug_name: Name of the drug to search for
            limit: Maximum number of results to return (max 100)

        Returns:
            Dict containing search results and metadata
        """
        try:
            limit = min(limit, MAX_LIMIT)

            # Try multiple search strategies
            search_queries = [
                f'products.brand_name:"{drug_name}"',
                f'products.generic_name:"{drug_name}"',
                f"products.active_ingredients.name:{drug_name}",
                f"products.active_ingredients.name:*{drug_name}*",
            ]

            results = None
            query_used = None

            for query in search_queries:
                try:
                    response = self.session.get(
                        self.base_url,
                        params={"search": query, "limit": limit},
                        timeout=REQUEST_TIMEOUT,
                    )
                    response.raise_for_status()
                    data = response.json()

                    if data.get("results"):
                        results = data
                        query_used = query
                        break

                except requests.exceptions.RequestException:
                    continue

            if not results:
                return {
                    "success": False,
                    "message": f"No FDA data found for drug: {drug_name}",
                    "results": [],
                    "query_attempted": search_queries,
                }

            # Process results for agent consumption
            processed_results = self._process_search_results(results)

            return {
                "success": True,
                "drug_name": drug_name,
                "query_used": query_used,
                "total_results": len(processed_results.get("results", [])),
                "results": processed_results.get("results", []),
                "timestamp": datetime.utcnow().isoformat(),
            }

        except Exception as e:
            logger.error(f"FDA drug search failed: {str(e)}")
            return {
                "success": False,
                "error": f"Drug search failed: {str(e)}",
                "drug_name": drug_name,
            }

    def search_drugs_by_sponsor(
        self, sponsor_name: str, limit: int = 20
    ) -> Dict[str, Any]:
        """
        Search for drugs by sponsor/manufacturer name

        Args:
            sponsor_name: Name of the sponsor/manufacturer
            limit: Maximum number of results to return

        Returns:
            Dict containing sponsor's drug portfolio
        """
        try:
            limit = min(limit, MAX_LIMIT)

            query = f'sponsor_name:"{sponsor_name}"'

            response = self.session.get(
                self.base_url,
                params={
                    "search": query,
                    "limit": limit,
                    "sort": "submissions.submission_status_date:desc",
                },
                timeout=30,
            )
            response.raise_for_status()
            data = response.json()

            if not data.get("results"):
                return {
                    "success": False,
                    "message": f"No drugs found for sponsor: {sponsor_name}",
                    "sponsor": sponsor_name,
                }

            processed_results = self._process_search_results(data)
            portfolio_analysis = self._analyze_sponsor_portfolio(
                processed_results["results"]
            )

            return {
                "success": True,
                "sponsor": sponsor_name,
                "total_drugs": len(processed_results["results"]),
                "portfolio_analysis": portfolio_analysis,
                "drugs": processed_results["results"],
                "timestamp": datetime.utcnow().isoformat(),
            }

        except Exception as e:
            logger.error(f"FDA sponsor search failed: {str(e)}")
            return {
                "success": False,
                "error": f"Sponsor search failed: {str(e)}",
                "sponsor": sponsor_name,
            }

    def search_cardiotoxic_drugs(self, limit: int = 50) -> Dict[str, Any]:
        """
        Search for drugs with known cardiotoxicity concerns

        Args:
            limit: Maximum number of results to return

        Returns:
            Dict containing cardiotoxic drugs and risk analysis
        """
        try:
            limit = min(limit, MAX_LIMIT)

            # Known cardiotoxic drug ingredients
            cardiotoxic_ingredients = [
                "trastuzumab",
                "doxorubicin",
                "sunitinib",
                "bevacizumab",
                "pertuzumab",
                "ado-trastuzumab",
                "anthracycline",
                "sorafenib",
            ]

            query = f"products.active_ingredients.name:({' OR '.join(cardiotoxic_ingredients)})"

            response = self.session.get(
                self.base_url,
                params={
                    "search": query,
                    "limit": limit,
                    "sort": "submissions.submission_status_date:desc",
                },
                timeout=30,
            )
            response.raise_for_status()
            data = response.json()

            if not data.get("results"):
                return {
                    "success": False,
                    "message": "No cardiotoxic drugs found in FDA database",
                }

            processed_results = self._process_search_results(data)
            risk_analysis = self._analyze_cardiotoxicity_risk(
                processed_results["results"]
            )

            return {
                "success": True,
                "total_drugs": len(processed_results["results"]),
                "risk_analysis": risk_analysis,
                "cardiotoxic_drugs": processed_results["results"],
                "search_criteria": cardiotoxic_ingredients,
                "timestamp": datetime.utcnow().isoformat(),
            }

        except Exception as e:
            logger.error(f"FDA cardiotoxic drug search failed: {str(e)}")
            return {
                "success": False,
                "error": f"Cardiotoxic drug search failed: {str(e)}",
            }

    def get_drug_approval_history(self, application_number: str) -> Dict[str, Any]:
        """
        Get detailed approval history for a specific FDA application

        Args:
            application_number: FDA application number (e.g., "NDA021743")

        Returns:
            Dict containing detailed approval history and regulatory timeline
        """
        try:
            query = f'application_number:"{application_number}"'

            response = self.session.get(
                self.base_url, params={"search": query, "limit": 5}, timeout=30
            )
            response.raise_for_status()
            data = response.json()

            if not data.get("results"):
                return {
                    "success": False,
                    "message": f"No application found: {application_number}",
                    "application_number": application_number,
                }

            drug = data["results"][0]
            processed_drug = self._process_drug_record(drug)
            approval_timeline = self._create_approval_timeline(drug)

            return {
                "success": True,
                "application_number": application_number,
                "drug_info": processed_drug,
                "approval_timeline": approval_timeline,
                "regulatory_summary": self._create_regulatory_summary(drug),
                "timestamp": datetime.utcnow().isoformat(),
            }

        except Exception as e:
            logger.error(f"FDA approval history search failed: {str(e)}")
            return {
                "success": False,
                "error": f"Approval history search failed: {str(e)}",
                "application_number": application_number,
            }

    def _process_search_results(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Process and enhance FDA API response data"""
        if "results" not in data:
            return data

        processed_results = []
        for result in data["results"]:
            processed_result = self._process_drug_record(result)
            processed_results.append(processed_result)

        return {**data, "results": processed_results}

    def _process_drug_record(self, record: Dict[str, Any]) -> Dict[str, Any]:
        """Process individual drug record for agent consumption"""
        processed = {
            "application_number": record.get("application_number"),
            "sponsor_name": record.get("sponsor_name"),
            "products": record.get("products", []),
            "submissions": record.get("submissions", []),
            "agent_summary": {},
        }

        # Extract key information for agents
        if record.get("products"):
            processed["agent_summary"] = {
                "product_count": len(record["products"]),
                "active_ingredients": self._extract_active_ingredients(
                    record["products"]
                ),
                "dosage_forms": self._extract_dosage_forms(record["products"]),
                "routes": self._extract_routes(record["products"]),
                "brand_names": [
                    p.get("brand_name")
                    for p in record["products"]
                    if p.get("brand_name")
                ],
                "generic_names": [
                    p.get("generic_name")
                    for p in record["products"]
                    if p.get("generic_name")
                ],
            }

        if record.get("submissions"):
            processed["agent_summary"].update(
                {
                    "submission_count": len(record["submissions"]),
                    "approval_dates": self._extract_approval_dates(
                        record["submissions"]
                    ),
                    "submission_types": self._extract_submission_types(
                        record["submissions"]
                    ),
                    "current_status": self._get_current_status(record["submissions"]),
                }
            )

        return processed

    def _extract_active_ingredients(self, products: List[Dict]) -> List[str]:
        """Extract unique active ingredients"""
        ingredients = set()
        for product in products:
            if "active_ingredients" in product:
                for ingredient in product["active_ingredients"]:
                    if "name" in ingredient:
                        ingredients.add(ingredient["name"])
        return list(ingredients)

    def _extract_dosage_forms(self, products: List[Dict]) -> List[str]:
        """Extract unique dosage forms"""
        forms = set()
        for product in products:
            if "dosage_form" in product:
                forms.add(product["dosage_form"])
        return list(forms)

    def _extract_routes(self, products: List[Dict]) -> List[str]:
        """Extract unique routes of administration"""
        routes = set()
        for product in products:
            if "route" in product:
                if isinstance(product["route"], list):
                    routes.update(product["route"])
                else:
                    routes.add(product["route"])
        return list(routes)

    def _extract_approval_dates(self, submissions: List[Dict]) -> List[str]:
        """Extract approval dates from submissions"""
        dates = []
        for submission in submissions:
            if submission.get("submission_status") == "Approved" and submission.get(
                "submission_status_date"
            ):
                dates.append(submission["submission_status_date"])
        return sorted(dates)

    def _extract_submission_types(self, submissions: List[Dict]) -> List[str]:
        """Extract unique submission types"""
        types = set()
        for submission in submissions:
            if "submission_type" in submission:
                types.add(submission["submission_type"])
        return list(types)

    def _get_current_status(self, submissions: List[Dict]) -> str:
        """Get the most recent submission status"""
        if not submissions:
            return "Unknown"

        # Sort by date and get most recent
        sorted_submissions = sorted(
            submissions, key=lambda x: x.get("submission_status_date", ""), reverse=True
        )

        return sorted_submissions[0].get("submission_status", "Unknown")

    def _analyze_sponsor_portfolio(self, drugs: List[Dict]) -> Dict[str, Any]:
        """Analyze sponsor's drug portfolio"""
        analysis = {
            "therapeutic_areas": {},
            "dosage_form_distribution": {},
            "approval_timeline": [],
            "active_ingredients": set(),
            "total_approved": 0,
        }

        for drug in drugs:
            summary = drug.get("agent_summary", {})

            # Count approved drugs
            if summary.get("current_status") == "Approved":
                analysis["total_approved"] += 1

            # Collect active ingredients
            for ingredient in summary.get("active_ingredients", []):
                analysis["active_ingredients"].add(ingredient)

            # Dosage form distribution
            for form in summary.get("dosage_forms", []):
                analysis["dosage_form_distribution"][form] = (
                    analysis["dosage_form_distribution"].get(form, 0) + 1
                )

            # Approval timeline
            for date in summary.get("approval_dates", []):
                analysis["approval_timeline"].append(
                    {
                        "date": date,
                        "drug": drug.get("application_number"),
                        "ingredients": summary.get("active_ingredients", []),
                    }
                )

        # Convert set to list for JSON serialization
        analysis["active_ingredients"] = list(analysis["active_ingredients"])
        analysis["approval_timeline"] = sorted(
            analysis["approval_timeline"], key=lambda x: x["date"]
        )

        return analysis

    def _analyze_cardiotoxicity_risk(self, drugs: List[Dict]) -> Dict[str, Any]:
        """Analyze cardiotoxicity risk across drugs"""
        risk_levels = {
            "HIGH": ["doxorubicin", "anthracycline"],
            "MODERATE": ["trastuzumab", "sunitinib", "bevacizumab", "pertuzumab"],
            "LOW": ["sorafenib"],
        }

        analysis = {
            "risk_distribution": {"HIGH": 0, "MODERATE": 0, "LOW": 0},
            "by_ingredient": {},
            "recommendations": [],
        }

        for drug in drugs:
            summary = drug.get("agent_summary", {})
            for ingredient in summary.get("active_ingredients", []):
                ingredient_lower = ingredient.lower()

                # Determine risk level
                risk_level = "LOW"
                for level, risk_ingredients in risk_levels.items():
                    if any(
                        risk_ing in ingredient_lower for risk_ing in risk_ingredients
                    ):
                        risk_level = level
                        break

                analysis["risk_distribution"][risk_level] += 1
                analysis["by_ingredient"][ingredient] = {
                    "risk_level": risk_level,
                    "application_number": drug.get("application_number"),
                    "sponsor": drug.get("sponsor_name"),
                }

        # Generate recommendations
        if analysis["risk_distribution"]["HIGH"] > 0:
            analysis["recommendations"].append(
                f"Monitor {analysis['risk_distribution']['HIGH']} high-risk cardiotoxic drugs closely"
            )

        if "trastuzumab" in [ing.lower() for ing in analysis["by_ingredient"].keys()]:
            analysis["recommendations"].append(
                "Consider ErbB4 co-targeting strategies for trastuzumab-based therapies"
            )

        return analysis

    def _create_approval_timeline(self, drug: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Create detailed approval timeline"""
        timeline = []

        for submission in drug.get("submissions", []):
            timeline.append(
                {
                    "date": submission.get("submission_status_date"),
                    "type": submission.get("submission_type"),
                    "status": submission.get("submission_status"),
                    "class_code": submission.get("submission_class_code"),
                    "priority": submission.get("review_priority"),
                }
            )

        return sorted(timeline, key=lambda x: x.get("date", ""))

    def _create_regulatory_summary(self, drug: Dict[str, Any]) -> Dict[str, Any]:
        """Create regulatory summary for agents"""
        submissions = drug.get("submissions", [])

        approved_submissions = [
            s for s in submissions if s.get("submission_status") == "Approved"
        ]

        return {
            "total_submissions": len(submissions),
            "approved_submissions": len(approved_submissions),
            "first_approval": min(
                [s.get("submission_status_date", "") for s in approved_submissions]
            )
            if approved_submissions
            else None,
            "latest_submission": max(
                [s.get("submission_status_date", "") for s in submissions]
            )
            if submissions
            else None,
            "has_priority_review": any(
                s.get("review_priority") == "Priority" for s in submissions
            ),
            "submission_types": list(
                set(
                    s.get("submission_type")
                    for s in submissions
                    if s.get("submission_type")
                )
            ),
        }


# Initialize the tool
fda_tool = FDADrugSearchTool()


def handler(event, context):
    """
    AWS Lambda handler for Amazon Bedrock Agentcore Gateway tool invocations

    Agentcore Gateway sends only the tool parameters, not the tool name.
    We need to infer the tool from the parameter structure.
    """
    try:
        logger.info(f"Received event: {json.dumps(event, default=str)}")

        # Agentcore Gateway sends only parameters, we need to infer the tool
        tool_name = infer_tool_from_parameters(event)
        parameters = event  # The entire event is the parameters

        logger.info(f"Inferred tool_name: '{tool_name}', parameters: {parameters}")

        if not tool_name:
            error_msg = f"Could not infer tool from parameters: {list(event.keys())}"
            logger.error(error_msg)
            return create_error_response(error_msg, event)

        # Route to appropriate tool function
        result = route_tool_call(tool_name, parameters)

        logger.info(f"Tool execution result: {json.dumps(result, default=str)}")

        # Return response in the format expected by Agentcore Gateway
        return create_success_response(result, event)

    except Exception as e:
        logger.error(f"Lambda handler error: {str(e)}", exc_info=True)
        return create_error_response(f"Internal error: {str(e)}", event)


def infer_tool_from_parameters(event: Dict[str, Any]) -> Optional[str]:
    """
    Infer the tool name from the parameter structure since Agentcore Gateway
    only sends parameters, not the tool name.

    Args:
        event: Event containing only the tool parameters

    Returns:
        Inferred tool name or None
    """
    event_keys = set(event.keys())

    # Tool 1: search_drugs_by_name - has drug_name parameter
    if "drug_name" in event_keys:
        return "search_drugs_by_name"

    # Tool 2: search_drugs_by_sponsor - has sponsor_name parameter
    if "sponsor_name" in event_keys:
        return "search_drugs_by_sponsor"

    # Tool 3: get_drug_approval_history - has application_number parameter
    if "application_number" in event_keys:
        return "get_drug_approval_history"

    # Tool 4: search_cardiotoxic_drugs - only has limit parameter (or no parameters)
    if event_keys == {"limit"} or len(event_keys) == 0:
        return "search_cardiotoxic_drugs"

    # If we only have limit, it could be any tool, but let's default to cardiotoxic search
    if event_keys == {"limit"}:
        return "search_cardiotoxic_drugs"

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
    - Agentcore Gateway formats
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

    # Method 6: Check for nested structures
    nested_fields = ["body", "request", "data", "payload"]
    for field in nested_fields:
        if field in event:
            nested_data = event[field]
            if isinstance(nested_data, str):
                try:
                    nested_data = json.loads(nested_data)
                except (json.JSONDecodeError, TypeError):
                    continue

            if isinstance(nested_data, dict):
                nested_tool_name, nested_parameters = parse_event_for_tool_invocation(
                    nested_data
                )
                if nested_tool_name:
                    logger.info(
                        f"Parsed from nested field '{field}': {nested_tool_name}"
                    )
                    return nested_tool_name, nested_parameters

    # Method 7: Last resort - try to infer from any string field that might be a tool name
    for key, value in event.items():
        if isinstance(value, str) and any(
            tool in value for tool in ["search_drugs", "get_drug", "cardiotoxic"]
        ):
            tool_name = value
            logger.info(f"Inferred tool name from field '{key}': {tool_name}")
            break

    logger.warning(
        f"Could not parse tool invocation from event. Keys: {list(event.keys())}"
    )
    return tool_name, parameters


def route_tool_call(tool_name: str, parameters: Dict[str, Any]) -> Dict[str, Any]:
    """
    Route tool calls to the appropriate FDA search function

    Args:
        tool_name: Name of the tool to invoke
        parameters: Parameters for the tool

    Returns:
        Dict: Tool execution result
    """
    # Normalize tool name (remove prefixes that might be added by Agentcore)
    normalized_tool_name = tool_name.replace("FDADrugSearchTool___", "").replace(
        "FDADrugSearchTool_", ""
    )

    logger.info(
        f"Routing tool call: {normalized_tool_name} with parameters: {parameters}"
    )

    try:
        if normalized_tool_name == "search_drugs_by_name":
            return fda_tool.search_drugs_by_name(
                drug_name=parameters.get("drug_name", ""),
                limit=int(parameters.get("limit", 10)),
            )
        elif normalized_tool_name == "search_drugs_by_sponsor":
            return fda_tool.search_drugs_by_sponsor(
                sponsor_name=parameters.get("sponsor_name", ""),
                limit=int(parameters.get("limit", 20)),
            )
        elif normalized_tool_name == "search_cardiotoxic_drugs":
            return fda_tool.search_cardiotoxic_drugs(
                limit=int(parameters.get("limit", 50))
            )
        elif normalized_tool_name == "get_drug_approval_history":
            return fda_tool.get_drug_approval_history(
                application_number=parameters.get("application_number", "")
            )
        else:
            return {
                "success": False,
                "error": f"Unknown tool: {normalized_tool_name}",
                "available_tools": [
                    "search_drugs_by_name",
                    "search_drugs_by_sponsor",
                    "search_cardiotoxic_drugs",
                    "get_drug_approval_history",
                ],
                "received_tool_name": tool_name,
                "normalized_tool_name": normalized_tool_name,
            }
    except ValueError as e:
        return {
            "success": False,
            "error": f"Parameter validation error: {str(e)}",
            "parameters": parameters,
        }
    except Exception as e:
        logger.error(f"Tool execution error: {str(e)}", exc_info=True)
        return {"success": False, "error": f"Tool execution failed: {str(e)}"}


def create_success_response(
    result: Dict[str, Any], original_event: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Create a success response in the format expected by Agentcore Gateway

    Args:
        result: Tool execution result
        original_event: Original Lambda event

    Returns:
        Dict: Formatted response
    """
    # Check if this looks like a Bedrock Agent event
    if "messageVersion" in original_event:
        # Return Bedrock Agent format
        return {
            "messageVersion": "1.0",
            "response": {
                "actionGroup": original_event.get("actionGroup", "FDADrugSearchTool"),
                "function": original_event.get("function", "unknown"),
                "functionResponse": {
                    "responseBody": {"TEXT": {"body": json.dumps(result)}}
                },
            },
        }
    else:
        # Return simple format for direct invocation or other gateways
        return {
            "statusCode": 200,
            "headers": {"Content-Type": "application/json"},
            "body": json.dumps(result),
        }


def create_error_response(
    error_message: str, original_event: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Create an error response in the format expected by Agentcore Gateway

    Args:
        error_message: Error message
        original_event: Original Lambda event

    Returns:
        Dict: Formatted error response
    """
    error_result = {
        "success": False,
        "error": error_message,
        "timestamp": datetime.utcnow().isoformat(),
    }

    # Check if this looks like a Bedrock Agent event
    if "messageVersion" in original_event:
        # Return Bedrock Agent format
        return {
            "messageVersion": "1.0",
            "response": {
                "actionGroup": original_event.get("actionGroup", "FDADrugSearchTool"),
                "function": original_event.get("function", "unknown"),
                "functionResponse": {
                    "responseBody": {"TEXT": {"body": json.dumps(error_result)}}
                },
            },
        }
    else:
        # Return simple format for direct invocation or other gateways
        return {
            "statusCode": 500,
            "headers": {"Content-Type": "application/json"},
            "body": json.dumps(error_result),
        }
