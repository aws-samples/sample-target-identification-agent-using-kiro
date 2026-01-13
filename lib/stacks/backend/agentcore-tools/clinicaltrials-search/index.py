"""
ClinicalTrials Search Tool for Amazon Bedrock Agentcore Gateway

This Lambda function implements ClinicalTrials.gov search tools that are exposed through
an Agentcore Gateway as MCP (Model Context Protocol) tools.

The function handles tool invocations from agents and returns structured responses
that agents can use for clinical trial discovery and analysis workflows.
"""

import json
import os
from typing import Dict, List, Optional, Any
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

# ClinicalTrials.gov API Configuration
CLINICALTRIALS_BASE_URL = os.environ.get(
    "CLINICALTRIALS_API_BASE_URL", "https://clinicaltrials.gov/api/v2/studies"
)
DEFAULT_LIMIT = 10
MAX_LIMIT = 100

# Request timeout configuration
REQUEST_TIMEOUT = int(os.environ.get("REQUEST_TIMEOUT", "30"))
MAX_RETRIES = int(os.environ.get("MAX_RETRIES", "3"))

# Mapping input parameters to ClinicalTrials.gov API v2 query keys
QUERY_MAP = {
    "condition": "query.cond",
    "location": "query.locn",
    "title": "query.titles",
    "intervention": "query.intr",
    "outcome": "query.outc",
    "sponsor": "query.spons",
    "lead_sponsor": "query.lead",
    "study_id": "query.id",
    "patient": "query.patient",
}


class ClinicalTrialsSearchTool:
    """ClinicalTrials Search Tool for Agentcore Gateway"""

    def __init__(self):
        self.base_url = CLINICALTRIALS_BASE_URL
        self.session = requests.Session()
        # Set timeout for all requests
        self.session.timeout = REQUEST_TIMEOUT

    def search_studies(
        self,
        query_fields: Optional[Dict[str, str]] = None,
        page_size: int = DEFAULT_LIMIT,
        max_pages: int = 1,
        fields: Optional[List[str]] = None,
    ) -> List[Dict[str, Any]]:
        """
        Search for clinical trials using ClinicalTrials.gov API v2

        Args:
            query_fields: Dictionary of search parameters
            page_size: Number of results per page
            max_pages: Maximum number of pages to fetch
            fields: List of fields to return

        Returns:
            List of clinical trial studies
        """
        query_fields = query_fields or {}
        fields = fields or [
            "NCTId",
            "BriefTitle",
            "OverallStatus",
            "InterventionName",
            "PrimaryOutcomeMeasure",
            "Phase",
            "StartDate",
            "CompletionDate",
            "LeadSponsorName",
        ]

        params = {
            "format": "json",
            "pageSize": min(page_size, MAX_LIMIT),
            "fields": ",".join(fields),
        }

        logger.info(f"Initial query fields: {json.dumps(query_fields, indent=2)}")

        # Map query fields to API parameters
        for key, value in query_fields.items():
            if key in QUERY_MAP and value:
                param_key = QUERY_MAP[key]
                param_val = value.strip()
                params[param_key] = param_val
                logger.info(f"Added query param: {param_key} = {param_val}")

        results = []
        next_token = None
        page = 0

        while page < max_pages:
            if next_token:
                params["pageToken"] = next_token
                logger.info(f"Fetching page {page + 1} with token: {next_token}")

            logger.info(
                f"Sending request to ClinicalTrials.gov with params: {json.dumps(params, indent=2)}"
            )

            try:
                response = self.session.get(self.base_url, params=params)
                logger.info(f"Requested URL: {response.url}")

                if response.status_code != 200:
                    logger.error(
                        f"API call failed with status code {response.status_code}"
                    )
                    raise Exception(
                        f"API call failed: {response.status_code} - {response.text}"
                    )

                data = response.json()
                page_results = data.get("studies", [])
                logger.info(f"Retrieved {len(page_results)} results on page {page + 1}")
                results.extend(page_results)

                next_token = data.get("nextPageToken")
                if not next_token:
                    logger.info("No more pages to fetch.")
                    break

                page += 1

            except requests.exceptions.RequestException as e:
                logger.error(f"Request failed: {str(e)}")
                raise Exception(f"Request failed: {str(e)}")

        logger.info(f"Total results retrieved: {len(results)}")
        return results

    def get_study_details(self, nct_id: str) -> Dict[str, Any]:
        """
        Get detailed information about a specific clinical trial

        Args:
            nct_id: NCT identifier for the clinical trial

        Returns:
            Detailed study information
        """
        logger.info(f"Fetching study details for NCT ID: {nct_id}")

        url = f"{self.base_url}/{nct_id}"
        params = {
            "format": "json",
            "markupFormat": "markdown",
            "fields": ",".join(
                [
                    "NCTId",
                    "BriefTitle",
                    "BriefSummary",
                    "Phase",
                    "StartDate",
                    "CompletionDate",
                    "OverallStatus",
                    "ConditionsModule",
                    "EligibilityModule",
                    "ArmsInterventionsModule",
                    "SponsorCollaboratorsModule",
                    "OutcomesModule",
                ]
            ),
        }

        logger.info(
            f"Sending request to ClinicalTrials.gov: {json.dumps(params, indent=2)}"
        )

        try:
            response = self.session.get(url, params=params)
            logger.info(f"Requested URL: {response.url}")

            if response.status_code != 200:
                logger.error(
                    f"Study details API failed with status {response.status_code}"
                )
                raise Exception(f"Study details API failed: {response.status_code}")

            study_data = response.json()
            logger.info("Study data retrieved successfully.")
            return study_data

        except requests.exceptions.RequestException as e:
            logger.error(f"Request failed: {str(e)}")
            raise Exception(f"Request failed: {str(e)}")

    def format_search_results(self, results: List[Dict[str, Any]]) -> str:
        """Format search results for agent consumption"""
        if not results:
            return "No clinical trials found matching the search criteria."

        formatted_results = []
        for study in results:
            protocol_section = study.get("protocolSection", {})
            identification = protocol_section.get("identificationModule", {})
            status = protocol_section.get("statusModule", {})
            design = protocol_section.get("designModule", {})
            arms_interventions = protocol_section.get("armsInterventionsModule", {})
            sponsors = protocol_section.get("sponsorCollaboratorsModule", {})

            study_info = {
                "nct_id": identification.get("nctId", "N/A"),
                "title": identification.get("briefTitle", "N/A"),
                "status": status.get("overallStatus", "N/A"),
                "phase": design.get("phases", ["N/A"])[0]
                if design.get("phases")
                else "N/A",
                "start_date": status.get("startDateStruct", {}).get("date", "N/A"),
                "completion_date": status.get("completionDateStruct", {}).get(
                    "date", "N/A"
                ),
                "interventions": [
                    intervention.get("name", "N/A")
                    for intervention in arms_interventions.get("interventions", [])
                ],
                "lead_sponsor": sponsors.get("leadSponsor", {}).get("name", "N/A"),
            }
            formatted_results.append(study_info)

        # Return valid JSON string without extra formatting
        return json.dumps(formatted_results)

    def format_study_details(self, study_data: Dict[str, Any]) -> str:
        """Format detailed study information for agent consumption"""
        protocol_section = study_data.get("protocolSection", {})
        identification = protocol_section.get("identificationModule", {})
        description = protocol_section.get("descriptionModule", {})
        status = protocol_section.get("statusModule", {})
        design = protocol_section.get("designModule", {})
        conditions = protocol_section.get("conditionsModule", {})
        eligibility = protocol_section.get("eligibilityModule", {})
        arms_interventions = protocol_section.get("armsInterventionsModule", {})
        outcomes = protocol_section.get("outcomesModule", {})
        sponsors = protocol_section.get("sponsorCollaboratorsModule", {})

        detailed_info = {
            "nct_id": identification.get("nctId", "N/A"),
            "title": identification.get("briefTitle", "N/A"),
            "summary": description.get("briefSummary", "N/A"),
            "detailed_description": description.get("detailedDescription", "N/A"),
            "status": status.get("overallStatus", "N/A"),
            "phase": design.get("phases", ["N/A"]),
            "study_type": design.get("studyType", "N/A"),
            "conditions": conditions.get("conditions", []),
            "interventions": [
                {
                    "type": intervention.get("type", "N/A"),
                    "name": intervention.get("name", "N/A"),
                    "description": intervention.get("description", "N/A"),
                }
                for intervention in arms_interventions.get("interventions", [])
            ],
            "primary_outcomes": [
                {
                    "measure": outcome.get("measure", "N/A"),
                    "description": outcome.get("description", "N/A"),
                    "time_frame": outcome.get("timeFrame", "N/A"),
                }
                for outcome in outcomes.get("primaryOutcomes", [])
            ],
            "eligibility": {
                "criteria": eligibility.get("eligibilityCriteria", "N/A"),
                "healthy_volunteers": eligibility.get("healthyVolunteers", "N/A"),
                "gender": eligibility.get("sex", "N/A"),
                "minimum_age": eligibility.get("minimumAge", "N/A"),
                "maximum_age": eligibility.get("maximumAge", "N/A"),
            },
            "sponsors": {
                "lead_sponsor": sponsors.get("leadSponsor", {}).get("name", "N/A"),
                "collaborators": [
                    collab.get("name", "N/A")
                    for collab in sponsors.get("collaborators", [])
                ],
            },
            "start_date": status.get("startDateStruct", {}).get("date", "N/A"),
            "completion_date": status.get("completionDateStruct", {}).get(
                "date", "N/A"
            ),
        }

        return json.dumps(detailed_info, indent=2)


def handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    AWS Lambda handler for ClinicalTrials search tool
    Supports multiple event formats:
    1. Direct arguments from AgentCore Gateway (most common)
    2. Bedrock Agent format
    3. MCP Gateway format

    Args:
        event: Lambda event containing tool invocation details
        context: Lambda context object

    Returns:
        Formatted response for Agentcore Gateway
    """
    logger.info(f"Lambda function invoked with event: {json.dumps(event, indent=2)}")

    # Detect event format and extract details
    function = ""
    parameters = {}
    agent = ""
    action_group = "clinicaltrials-target"

    # Check for direct argument format (AgentCore Gateway)
    if any(
        key in event
        for key in [
            "condition",
            "intervention",
            "title",
            "outcome",
            "location",
            "sponsor",
            "lead_sponsor",
            "study_id",
            "patient",
            "limit",
        ]
    ):
        # Direct arguments format - this is a search_trials call
        function = "search_trials"
        parameters = event.copy()
        agent = "agentcore-gateway"
        logger.info("Detected direct arguments format (search_trials)")

    elif "nctId" in event:
        # Direct arguments format - this is a get_trial_details call
        function = "get_trial_details"
        parameters = event.copy()
        agent = "agentcore-gateway"
        logger.info("Detected direct arguments format (get_trial_details)")

    elif "tool_name" in event:
        # MCP Gateway format
        tool_name = event.get("tool_name", "")
        parameters = event.get("parameters", {})
        agent = "mcp-gateway"
        action_group = "clinicaltrials-target"
        function = tool_name
        logger.info("Detected MCP Gateway format")

    elif "function" in event or "actionGroup" in event:
        # Bedrock Agent format
        agent = event.get("agent", "")
        action_group = event.get("actionGroup", "")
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
            function = params.get("name", "").replace("clinicaltrials-target___", "")
            parameters = params.get("arguments", {})
            action_group = "clinicaltrials-target"
            agent = "mcp-gateway"
            logger.info(f"Extracted from MCP method call: function={function}")

    else:
        logger.info("Unknown event format, attempting to parse...")
        logger.info(f"Event keys: {list(event.keys())}")

    logger.info("Final extracted values:")
    logger.info(f"  Agent: {agent}")
    logger.info(f"  Action Group: {action_group}")
    logger.info(f"  Function: {function}")
    logger.info(f"  Parameters: {json.dumps(parameters, indent=2)}")

    # Initialize the tool
    tool = ClinicalTrialsSearchTool()

    try:
        if function == "search_trials":
            # Extract search parameters
            query_fields = {
                "condition": parameters.get("condition"),
                "intervention": parameters.get("intervention"),
                "title": parameters.get("title"),
                "outcome": parameters.get("outcome"),
                "location": parameters.get("location"),
                "sponsor": parameters.get("sponsor"),
                "lead_sponsor": parameters.get("lead_sponsor"),
                "study_id": parameters.get("study_id"),
                "patient": parameters.get("patient"),
            }

            # Remove None values
            query_fields = {k: v for k, v in query_fields.items() if v is not None}

            logger.info(
                f"Mapped Query Fields for API: {json.dumps(query_fields, indent=2)}"
            )

            # Get limit parameter
            limit = parameters.get("limit", DEFAULT_LIMIT)
            if isinstance(limit, str):
                try:
                    limit = int(limit)
                except ValueError:
                    limit = DEFAULT_LIMIT

            # Search for trials
            results = tool.search_studies(
                query_fields=query_fields,
                page_size=min(limit, MAX_LIMIT),
                max_pages=1,
                fields=[
                    "NCTId",
                    "BriefTitle",
                    "OverallStatus",
                    "InterventionName",
                    "Phase",
                    "StartDate",
                    "CompletionDate",
                    "LeadSponsorName",
                ],
            )

            logger.info("Printing summary of retrieved studies:")
            for study in results:
                protocol_section = study.get("protocolSection", {})
                identification = protocol_section.get("identificationModule", {})
                study_id = identification.get("nctId")
                title = identification.get("briefTitle")
                logger.info(f" - {study_id} | {title}")

            # Format results
            formatted_results = tool.format_search_results(results)

            response_body = {
                "TEXT": {
                    "body": f"Here are the clinical trial search results from ClinicalTrials.gov:\n\n{formatted_results}"
                }
            }

        elif function == "get_trial_details":
            nct_id = parameters.get("nctId")
            if not nct_id:
                raise ValueError("Missing or invalid NCT ID.")

            # Get study details
            study = tool.get_study_details(nct_id)

            # Format detailed results
            formatted_details = tool.format_study_details(study)

            response_body = {
                "TEXT": {
                    "body": f"Detailed information for clinical trial {nct_id}:\n\n{formatted_details}"
                }
            }

        else:
            raise ValueError(f"Unsupported function: {function}")

        # Create successful response
        function_response = {
            "actionGroup": action_group,
            "function": function,
            "functionResponse": {"responseBody": response_body},
        }

    except Exception as e:
        logger.error(f"Exception occurred: {str(e)}")

        # Create error response
        response_body = {
            "TEXT": {
                "body": f"An error occurred while searching clinical trials: {str(e)}"
            }
        }

        function_response = {
            "actionGroup": action_group,
            "function": function,
            "functionResponse": {
                "responseState": "FAILURE",
                "responseBody": response_body,
            },
        }

    # Create final response
    action_response = {
        "messageVersion": "1.0",
        "response": function_response,
        "sessionAttributes": event.get("sessionAttributes", {}),
        "promptSessionAttributes": event.get("promptSessionAttributes", {}),
    }

    logger.info(
        f"Final Formatted Lambda Response: {json.dumps(action_response, indent=2)}"
    )

    return action_response
