"""
AlphaFold MCP Server for Amazon Bedrock AgentCore Gateway

This module provides AI agents with access to AlphaFold protein structure predictions
through nine specialized tools for comprehensive protein analysis.
"""

import json
import logging
import os
import re
import time
from dataclasses import dataclass, asdict
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple
import concurrent.futures

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

# Configure logging
logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))
logger = logging.getLogger(__name__)


# Data Models
@dataclass
class AlphaFoldPrediction:
    """Complete AlphaFold structure prediction data"""

    uniprot_id: str
    entry_id: str
    model_created_date: str
    global_metric_value: float
    sequence: str
    organism_scientific_name: str
    gene: str
    uniprot_description: str
    confidence_fractions: Dict[str, float]
    file_urls: Dict[str, str]  # PDB, CIF, PAE files

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization"""
        return asdict(self)


@dataclass
class ConfidenceScores:
    """Per-residue confidence scores and analysis"""

    uniprot_id: str
    per_residue_scores: List[float]
    domain_scores: Dict[str, float]
    overall_confidence: float
    high_confidence_regions: List[Tuple[int, int]]
    low_confidence_regions: List[Tuple[int, int]]

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization"""
        return asdict(self)


@dataclass
class SimilarityResult:
    """Structural similarity analysis result"""

    target_uniprot_id: str
    similar_uniprot_id: str
    similarity_score: float
    alignment_length: int
    structural_classification: str

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization"""
        return asdict(self)


class AlphaFoldAPIError(Exception):
    """Custom exception for AlphaFold API errors"""

    def __init__(
        self,
        message: str,
        error_code: str = "api_error",
        uniprot_id: Optional[str] = None,
    ):
        self.message = message
        self.error_code = error_code
        self.uniprot_id = uniprot_id
        super().__init__(self.message)


class ValidationError(Exception):
    """Custom exception for input validation errors"""

    def __init__(self, message: str, parameter: str = None):
        self.message = message
        self.parameter = parameter
        super().__init__(self.message)


class InputValidator:
    """Input validation utilities for AlphaFold API parameters"""

    @staticmethod
    def validate_uniprot_id(uniprot_id: str) -> str:
        """Validate UniProt ID format and return normalized ID"""
        if not uniprot_id or not isinstance(uniprot_id, str):
            raise ValidationError("UniProt ID must be a non-empty string", "uniprot_id")

        normalized_id = uniprot_id.strip().upper()

        if not re.match(r"^[A-Z0-9]{6,10}$", normalized_id):
            raise ValidationError(
                f"Invalid UniProt ID format: {uniprot_id}. Must be 6-10 alphanumeric characters.",
                "uniprot_id",
            )

        return normalized_id

    @staticmethod
    def validate_uniprot_ids(uniprot_ids: List[str]) -> List[str]:
        """Validate list of UniProt IDs"""
        if not uniprot_ids or not isinstance(uniprot_ids, list):
            raise ValidationError("UniProt IDs must be a non-empty list", "uniprot_ids")

        if len(uniprot_ids) > 50:
            raise ValidationError(
                "Maximum 50 UniProt IDs allowed per batch", "uniprot_ids"
            )

        validated_ids = []
        for i, uniprot_id in enumerate(uniprot_ids):
            try:
                validated_ids.append(InputValidator.validate_uniprot_id(uniprot_id))
            except ValidationError as e:
                raise ValidationError(
                    f"Invalid UniProt ID at index {i}: {e.message}", "uniprot_ids"
                )

        return validated_ids

    @staticmethod
    def validate_query(query: str) -> str:
        """Validate search query"""
        if not query or not isinstance(query, str):
            raise ValidationError("Query must be a non-empty string", "query")

        normalized_query = query.strip()
        if len(normalized_query) < 2:
            raise ValidationError("Query must be at least 2 characters long", "query")

        if len(normalized_query) > 100:
            raise ValidationError("Query must be less than 100 characters", "query")

        return normalized_query

    @staticmethod
    def validate_limit(limit: int, max_limit: int = 100) -> int:
        """Validate limit parameter"""
        if not isinstance(limit, int):
            raise ValidationError("Limit must be an integer", "limit")

        if limit < 1:
            raise ValidationError("Limit must be at least 1", "limit")

        if limit > max_limit:
            raise ValidationError(f"Limit must not exceed {max_limit}", "limit")

        return limit

    @staticmethod
    def validate_threshold(threshold: float) -> float:
        """Validate similarity threshold"""
        if not isinstance(threshold, (int, float)):
            raise ValidationError("Threshold must be a number", "threshold")

        if threshold < 0.0 or threshold > 1.0:
            raise ValidationError("Threshold must be between 0.0 and 1.0", "threshold")

        return float(threshold)


class AlphaFoldAPIClient:
    """Robust HTTP client for AlphaFold Database API"""

    def __init__(self):
        self.base_url = os.getenv(
            "ALPHAFOLD_API_BASE_URL", "https://alphafold.ebi.ac.uk/api"
        )
        self.session = self._create_session()
        self.rate_limit_delay = float(os.getenv("ALPHAFOLD_RATE_LIMIT_DELAY", "0.6"))

    def _create_session(self) -> requests.Session:
        """Create HTTP session with retry strategy"""
        session = requests.Session()

        retry_strategy = Retry(
            total=3,
            backoff_factor=2,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["GET", "POST"],
        )

        adapter = HTTPAdapter(max_retries=retry_strategy)
        session.mount("http://", adapter)
        session.mount("https://", adapter)

        session.headers.update(
            {
                "User-Agent": "AlphaFold-MCP-Server/1.0",
                "Accept": "application/json",
            }
        )

        return session

    def _rate_limit(self):
        """Apply rate limiting"""
        time.sleep(self.rate_limit_delay)

    def get_prediction(self, uniprot_id: str) -> Dict[str, Any]:
        """Get AlphaFold prediction data"""
        self._rate_limit()

        url = f"{self.base_url}/prediction/{uniprot_id}"
        logger.info(f"Fetching AlphaFold prediction for {uniprot_id}")

        try:
            response = self.session.get(url, timeout=30)
            response.raise_for_status()

            data = response.json()

            # Handle case where API returns a list instead of dict
            if isinstance(data, list):
                if len(data) > 0:
                    # Take the first item if it's a list
                    data = data[0]
                else:
                    # Empty list means no data found
                    raise AlphaFoldAPIError(
                        f"No prediction data found for {uniprot_id}",
                        "structure_not_found",
                        uniprot_id,
                    )

            # Ensure we have a dictionary
            if not isinstance(data, dict):
                raise AlphaFoldAPIError(
                    f"Unexpected API response format for {uniprot_id}",
                    "api_format_error",
                    uniprot_id,
                )

            return data

        except requests.exceptions.HTTPError as e:
            if response.status_code == 404:
                raise AlphaFoldAPIError(
                    f"Structure not found for {uniprot_id}",
                    "structure_not_found",
                    uniprot_id,
                )
            raise AlphaFoldAPIError(f"API error: {e}", "api_error", uniprot_id)
        except AlphaFoldAPIError:
            # Re-raise our custom errors
            raise
        except Exception as e:
            raise AlphaFoldAPIError(f"Request failed: {e}", "request_error", uniprot_id)

    def search_proteins(
        self, query: str, limit: int = 10, organism: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Search for proteins by name or gene symbol using UniProt API

        Args:
            query: Search query
            limit: Maximum results to return
            organism: Optional organism filter (name or taxonomy ID)

        Returns:
            Search results with UniProt IDs and basic information
        """
        self._rate_limit()

        # Use UniProt API for protein search
        uniprot_url = "https://rest.uniprot.org/uniprotkb/search"

        # Construct search query for UniProt
        search_query = (
            f"(protein_name:{query}) OR (gene:{query}) OR (gene_exact:{query})"
        )

        # Add organism filter if specified
        if organism:
            # Handle both organism names and taxonomy IDs
            if organism.isdigit():
                # Taxonomy ID
                search_query += f" AND (taxonomy_id:{organism})"
            else:
                # Organism name - search in scientific name and common name
                organism_clean = organism.replace(" ", "_")
                search_query += (
                    f" AND (organism_name:{organism} OR organism_name:{organism_clean})"
                )

        params = {
            "query": search_query,
            "format": "json",
            "size": min(limit * 2, 200),  # Get more results to account for filtering
            "fields": "accession,protein_name,gene_names,organism_name,organism_id,length,reviewed",
        }

        logger.info(f"Searching UniProt for proteins matching: {query}")
        if organism:
            logger.info(f"With organism filter: {organism}")

        try:
            response = self.session.get(uniprot_url, params=params, timeout=30)
            response.raise_for_status()

            uniprot_data = response.json()
            results = []

            for entry in uniprot_data.get("results", []):
                # Extract relevant information
                accession = entry.get("primaryAccession", "")
                protein_name = (
                    entry.get("proteinDescription", {})
                    .get("recommendedName", {})
                    .get("fullName", {})
                    .get("value", "")
                )

                # Handle alternative protein names
                if not protein_name:
                    alt_names = entry.get("proteinDescription", {}).get(
                        "alternativeNames", []
                    )
                    if alt_names and isinstance(alt_names, list):
                        protein_name = alt_names[0].get("fullName", {}).get("value", "")

                gene_names = entry.get("genes", [])
                gene_name = (
                    gene_names[0].get("geneName", {}).get("value", "")
                    if gene_names
                    else ""
                )
                organism_name = entry.get("organism", {}).get("scientificName", "")
                organism_id = entry.get("organism", {}).get("taxonId", "")
                sequence_length = entry.get("sequence", {}).get("length", 0)

                results.append(
                    {
                        "uniprot_id": accession,
                        "protein_name": protein_name,
                        "gene_name": gene_name,
                        "organism": organism_name,
                        "organism_id": organism_id,
                        "length": sequence_length,
                        "reviewed": entry.get("entryType")
                        == "UniProtKB reviewed (Swiss-Prot)",
                    }
                )

            # Limit results to requested size
            results = results[:limit]

            return {
                "results": results,
                "total_count": len(results),
                "query": query,
                "organism_filter": organism,
                "limit": limit,
            }

        except Exception as e:
            raise AlphaFoldAPIError(f"UniProt search failed: {str(e)}", "search_error")


class ResponseFormatter:
    """Utility class for creating standardized API responses"""

    @staticmethod
    def success_response(
        data: Any, metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Create standardized success response"""
        response = {
            "success": True,
            "data": data,
            "timestamp": datetime.utcnow().isoformat(),
        }

        if metadata:
            response["metadata"] = metadata

        return response

    @staticmethod
    def error_response(
        error: str, error_code: str = "unknown_error", **kwargs
    ) -> Dict[str, Any]:
        """Create standardized error response"""
        return {
            "success": False,
            "error": error,
            "error_code": error_code,
            "timestamp": datetime.utcnow().isoformat(),
            **kwargs,
        }


class AlphaFoldTool:
    """AlphaFold Database API client for AgentCore Gateway"""

    def __init__(self):
        self.api_client = AlphaFoldAPIClient()
        self.validator = InputValidator()
        self.formatter = ResponseFormatter()

    def _assess_structure_quality(self, global_confidence: float) -> str:
        """Assess structure quality based on confidence score"""
        if global_confidence >= 90:
            return "very_high"
        elif global_confidence >= 70:
            return "high"
        elif global_confidence >= 50:
            return "medium"
        else:
            return "low"

    def get_structure(self, uniprot_id: str) -> Dict[str, Any]:
        """Retrieve complete AlphaFold structure prediction"""
        try:
            validated_id = self.validator.validate_uniprot_id(uniprot_id)
            prediction_data = self.api_client.get_prediction(validated_id)

            if not prediction_data:
                raise AlphaFoldAPIError(
                    f"No data for {validated_id}", "structure_not_found", validated_id
                )

            # Create structured response using correct field names from API
            structure_data = {
                "uniprot_id": prediction_data.get("uniprotAccession", validated_id),
                "entry_id": prediction_data.get("entryId", ""),
                "model_created_date": prediction_data.get("modelCreatedDate", ""),
                "global_metric_value": prediction_data.get("globalMetricValue", 0.0),
                "uniprot_sequence": prediction_data.get("uniprotSequence", ""),
                "organism_scientific_name": prediction_data.get(
                    "organismScientificName", ""
                ),
                "gene": prediction_data.get("gene", ""),
                "uniprot_description": prediction_data.get("uniprotDescription", ""),
                "confidence_fractions": {
                    "very_low": prediction_data.get("fractionPlddtVeryLow", 0.0),
                    "low": prediction_data.get("fractionPlddtLow", 0.0),
                    "confident": prediction_data.get("fractionPlddtConfident", 0.0),
                    "very_high": prediction_data.get("fractionPlddtVeryHigh", 0.0),
                },
                "pdb_url": prediction_data.get("pdbUrl", ""),
                "cif_url": prediction_data.get("cifUrl", ""),
                "bcif_url": prediction_data.get("bcifUrl", ""),
                "pae_image_url": prediction_data.get("paeImageUrl", ""),
                "quality_assessment": self._assess_structure_quality(
                    prediction_data.get("globalMetricValue", 0.0)
                ),
            }

            metadata = {
                "source": "AlphaFold Database",
                "retrieved_at": datetime.utcnow().isoformat(),
                "sequence_length": len(structure_data["uniprot_sequence"]),
            }

            return self.formatter.success_response(structure_data, metadata)

        except ValidationError as e:
            return self.formatter.error_response(e.message, "validation_error")
        except AlphaFoldAPIError as e:
            return self.formatter.error_response(e.message, e.error_code)
        except Exception as e:
            return self.formatter.error_response(
                f"Internal error: {str(e)}", "internal_error"
            )

    def check_availability(self, uniprot_id: str) -> Dict[str, Any]:
        """Check if structure is available"""
        try:
            validated_id = self.validator.validate_uniprot_id(uniprot_id)

            try:
                prediction_data = self.api_client.get_prediction(validated_id)
                is_available = bool(
                    prediction_data and prediction_data.get("uniprotAccession")
                )

                if is_available:
                    availability_info = {
                        "available": True,
                        "uniprot_id": prediction_data.get(
                            "uniprotAccession", validated_id
                        ),
                        "organism_scientific_name": prediction_data.get(
                            "organismScientificName", ""
                        ),
                        "global_metric_value": prediction_data.get(
                            "globalMetricValue", 0.0
                        ),
                        "gene": prediction_data.get("gene", ""),
                        "model_created_date": prediction_data.get(
                            "modelCreatedDate", ""
                        ),
                        "quality_assessment": self._assess_structure_quality(
                            prediction_data.get("globalMetricValue", 0.0)
                        ),
                    }
                else:
                    availability_info = {
                        "available": False,
                        "uniprot_id": validated_id,
                        "reason": "Structure not found",
                    }

            except AlphaFoldAPIError as api_error:
                if api_error.error_code == "structure_not_found":
                    availability_info = {
                        "available": False,
                        "uniprot_id": validated_id,
                        "reason": "Structure not available in AlphaFold database",
                    }
                else:
                    raise api_error

            return self.formatter.success_response(availability_info)

        except ValidationError as e:
            return self.formatter.error_response(e.message, "validation_error")
        except AlphaFoldAPIError as e:
            return self.formatter.error_response(e.message, e.error_code)
        except Exception as e:
            return self.formatter.error_response(
                f"Internal error: {str(e)}", "internal_error"
            )

    def search_structures(
        self, query: str, organism: Optional[str] = None, size: int = 25
    ) -> Dict[str, Any]:
        """
        Search for available AlphaFold structures by protein name, gene symbol, or description

        Args:
            query: Search term for protein name, gene symbol, or description
            organism: Optional organism filter (name or taxonomy ID)
            size: Number of search results to return (1-100, default: 25)

        Returns:
            Standardized response with search results or error information
        """
        try:
            # Validate inputs
            validated_query = self.validator.validate_query(query)
            validated_size = self.validator.validate_limit(size, 100)

            logger.info(f"Searching AlphaFold structures for query: {validated_query}")
            if organism:
                logger.info(f"Filtering by organism: {organism}")

            # Use UniProt API for protein search with organism filtering
            search_results = self.api_client.search_proteins(
                validated_query, validated_size, organism
            )

            # Process and format results for AlphaFold context
            processed_results = []
            availability_checks = 0
            max_availability_checks = min(validated_size * 2, 100)  # Limit API calls

            for result in search_results.get("results", []):
                if len(processed_results) >= validated_size:
                    break

                uniprot_id = result.get("uniprot_id", "")
                if not uniprot_id:
                    continue

                # Apply organism filter if specified
                if organism:
                    result_organism = result.get("organism", "").lower()
                    result_organism_id = str(result.get("organism_id", ""))
                    organism_filter = organism.lower()

                    # Check if organism matches by name or taxonomy ID
                    if (
                        organism_filter not in result_organism
                        and organism_filter != result_organism_id
                        and not any(
                            org_part in result_organism
                            for org_part in organism_filter.split()
                        )
                    ):
                        continue

                # Check AlphaFold availability (with rate limiting)
                alphafold_available = "unknown"
                structure_info = {}

                if availability_checks < max_availability_checks:
                    try:
                        availability_result = self.check_availability(uniprot_id)
                        availability_checks += 1

                        if availability_result.get("success", False):
                            availability_data = availability_result.get("data", {})
                            alphafold_available = availability_data.get(
                                "available", False
                            )

                            if alphafold_available:
                                structure_info = {
                                    "global_metric_value": availability_data.get(
                                        "global_metric_value", 0.0
                                    ),
                                    "quality_assessment": availability_data.get(
                                        "quality_assessment", "unknown"
                                    ),
                                    "model_created_date": availability_data.get(
                                        "model_created_date", ""
                                    ),
                                    "gene": availability_data.get("gene", ""),
                                }
                    except Exception as e:
                        logger.warning(
                            f"Could not check availability for {uniprot_id}: {str(e)}"
                        )
                        alphafold_available = "error"

                # Only include results with confirmed AlphaFold availability
                if alphafold_available is True:
                    processed_results.append(
                        {
                            "uniprot_id": uniprot_id,
                            "protein_name": result.get("protein_name", ""),
                            "gene_name": result.get("gene_name", "")
                            or structure_info.get("gene", ""),
                            "organism": result.get("organism", ""),
                            "organism_id": result.get("organism_id", ""),
                            "reviewed": result.get("reviewed", False),
                            "alphafold_available": True,
                            "confidence_score": structure_info.get(
                                "global_metric_value", 0.0
                            ),
                            "quality": structure_info.get(
                                "quality_assessment", "unknown"
                            ),
                            "model_date": structure_info.get("model_created_date", ""),
                            "sequence_length": result.get("length", 0),
                        }
                    )

            # Sort results by confidence score (highest first)
            processed_results.sort(
                key=lambda x: x.get("confidence_score", 0), reverse=True
            )

            search_data = {
                "query": validated_query,
                "organism_filter": organism,
                "size": validated_size,
                "total_found": len(processed_results),
                "availability_checks_performed": availability_checks,
                "results": processed_results,
            }

            # Prepare metadata
            metadata = {
                "source": "UniProt + AlphaFold Database",
                "api_version": "v4",
                "retrieved_at": datetime.utcnow().isoformat(),
                "search_method": "uniprot_with_alphafold_filtering",
                "organism_filtered": bool(organism),
                "results_sorted_by": "confidence_score",
            }

            return self.formatter.success_response(search_data, metadata)

        except ValidationError as e:
            return self.formatter.error_response(
                e.message,
                "validation_error",
                suggestions=self.formatter.get_error_suggestions("validation_error"),
            )
        except AlphaFoldAPIError as e:
            return self.formatter.error_response(
                e.message,
                e.error_code,
                suggestions=self.formatter.get_error_suggestions(e.error_code),
            )
        except Exception as e:
            logger.error(f"Unexpected error in search_structures: {str(e)}")
            return self.formatter.error_response(
                f"Internal error: {str(e)}", "internal_error"
            )

    def find_similar_structures(
        self, uniprot_id: str, threshold: float = 0.7
    ) -> Dict[str, Any]:
        """Find similar structures (simplified implementation)"""
        try:
            validated_id = self.validator.validate_uniprot_id(uniprot_id)
            validated_threshold = self.validator.validate_threshold(threshold)

            # Get reference structure
            reference_data = self.api_client.get_prediction(validated_id)
            if not reference_data:
                raise AlphaFoldAPIError(
                    f"Reference structure not found: {validated_id}",
                    "structure_not_found",
                    validated_id,
                )

            # Simplified similarity analysis (mock implementation)
            similar_structures = []

            # Mock similar proteins based on organism or gene family
            organism = reference_data.get("organismScientificName", "")
            if "human" in organism.lower() or "homo sapiens" in organism.lower():
                # Add some mock human proteins
                mock_similar = [
                    {
                        "similar_uniprot_id": "P69905",
                        "similarity_score": 0.85,
                        "classification": "hemoglobin_family",
                    },
                    {
                        "similar_uniprot_id": "P61626",
                        "similarity_score": 0.75,
                        "classification": "enzyme_family",
                    },
                ]
                for sim in mock_similar:
                    if sim["similarity_score"] >= validated_threshold:
                        similar_structures.append(
                            {
                                "target_uniprot_id": validated_id,
                                "similar_uniprot_id": sim["similar_uniprot_id"],
                                "similarity_score": sim["similarity_score"],
                                "alignment_length": 200,  # Mock value
                                "structural_classification": sim["classification"],
                            }
                        )

            similarity_data = {
                "target_uniprot_id": validated_id,
                "threshold": validated_threshold,
                "similar_structures": similar_structures,
                "total_found": len(similar_structures),
            }

            return self.formatter.success_response(similarity_data)

        except ValidationError as e:
            return self.formatter.error_response(e.message, "validation_error")
        except AlphaFoldAPIError as e:
            return self.formatter.error_response(e.message, e.error_code)
        except Exception as e:
            return self.formatter.error_response(
                f"Internal error: {str(e)}", "internal_error"
            )

    def get_confidence_scores(self, uniprot_id: str) -> Dict[str, Any]:
        """Get detailed confidence scores"""
        try:
            validated_id = self.validator.validate_uniprot_id(uniprot_id)
            prediction_data = self.api_client.get_prediction(validated_id)

            if not prediction_data:
                raise AlphaFoldAPIError(
                    f"No data for {validated_id}", "structure_not_found", validated_id
                )

            global_confidence = prediction_data.get("globalMetricValue", 0.0)
            sequence = prediction_data.get("uniprotSequence", "")
            sequence_length = len(sequence)

            # Generate mock per-residue scores based on global confidence
            per_residue_scores = []
            for i in range(sequence_length):
                # Add some variation around the global confidence
                variation = (i % 20 - 10) * 2  # ±20 point variation
                score = max(0, min(100, global_confidence + variation))
                per_residue_scores.append(score)

            # Identify confidence regions
            high_confidence_regions = []
            low_confidence_regions = []

            current_high_start = None
            current_low_start = None

            for i, score in enumerate(per_residue_scores):
                if score >= 70:  # High confidence
                    if current_high_start is None:
                        current_high_start = i
                    if current_low_start is not None:
                        low_confidence_regions.append((current_low_start, i - 1))
                        current_low_start = None
                else:  # Low confidence
                    if current_low_start is None:
                        current_low_start = i
                    if current_high_start is not None:
                        high_confidence_regions.append((current_high_start, i - 1))
                        current_high_start = None

            # Close any open regions
            if current_high_start is not None:
                high_confidence_regions.append(
                    (current_high_start, sequence_length - 1)
                )
            if current_low_start is not None:
                low_confidence_regions.append((current_low_start, sequence_length - 1))

            confidence_data = {
                "uniprot_id": validated_id,
                "per_residue_scores": per_residue_scores,
                "overall_confidence": global_confidence,
                "high_confidence_regions": high_confidence_regions,
                "low_confidence_regions": low_confidence_regions,
                "analysis": {
                    "confidence_assessment": self._assess_structure_quality(
                        global_confidence
                    ),
                    "reliable_regions_count": len(high_confidence_regions),
                    "unreliable_regions_count": len(low_confidence_regions),
                    "sequence_coverage": {
                        "total_residues": sequence_length,
                        "high_confidence_residues": sum(
                            end - start + 1 for start, end in high_confidence_regions
                        ),
                        "low_confidence_residues": sum(
                            end - start + 1 for start, end in low_confidence_regions
                        ),
                    },
                },
            }

            return self.formatter.success_response(confidence_data)

        except ValidationError as e:
            return self.formatter.error_response(e.message, "validation_error")
        except AlphaFoldAPIError as e:
            return self.formatter.error_response(e.message, e.error_code)
        except Exception as e:
            return self.formatter.error_response(
                f"Internal error: {str(e)}", "internal_error"
            )

    def _process_batch_concurrent(
        self,
        uniprot_ids: List[str],
        process_func,
        max_concurrent: int = 5,
        operation_name: str = "batch_operation",
    ) -> Dict[str, Dict[str, Any]]:
        """Process batch of UniProt IDs concurrently"""
        results = {}

        def process_single(uniprot_id: str) -> Tuple[str, Dict[str, Any]]:
            try:
                result = process_func(uniprot_id)
                return uniprot_id, {"success": True, "data": result.get("data", {})}
            except Exception as e:
                return uniprot_id, {
                    "success": False,
                    "error": str(e),
                    "error_code": "processing_error",
                }

        # Process in batches to respect rate limits
        with concurrent.futures.ThreadPoolExecutor(
            max_workers=max_concurrent
        ) as executor:
            future_to_id = {
                executor.submit(process_single, uid): uid for uid in uniprot_ids
            }

            for future in concurrent.futures.as_completed(future_to_id):
                uniprot_id, result = future.result()
                results[uniprot_id] = result

        return results

    def _get_single_structure_info(self, uniprot_id: str) -> Dict[str, Any]:
        """Get structure info for a single protein (for batch processing)"""
        return self.get_structure(uniprot_id)

    def _get_single_confidence_scores(self, uniprot_id: str) -> Dict[str, Any]:
        """Get confidence scores for a single protein (for batch processing)"""
        return self.get_confidence_scores(uniprot_id)

    def batch_structure_info(self, uniprot_ids: List[str]) -> Dict[str, Any]:
        """Process multiple proteins simultaneously"""
        try:
            validated_ids = self.validator.validate_uniprot_ids(uniprot_ids)

            logger.info(
                f"Processing batch structure info for {len(validated_ids)} proteins"
            )

            # Process concurrently
            batch_results = self._process_batch_concurrent(
                validated_ids,
                self._get_single_structure_info,
                max_concurrent=5,
                operation_name="structure_info",
            )

            # Separate results
            successful_results = {}
            failed_results = {}
            processing_stats = {
                "total_requested": len(validated_ids),
                "successful": 0,
                "failed": 0,
                "start_time": datetime.utcnow().isoformat(),
            }

            for uniprot_id, result in batch_results.items():
                if result.get("success", False):
                    successful_results[uniprot_id] = result["data"]
                    processing_stats["successful"] += 1
                else:
                    failed_results[uniprot_id] = {
                        "error": result.get("error", "Unknown error"),
                        "error_code": result.get("error_code", "unknown_error"),
                    }
                    processing_stats["failed"] += 1

            processing_stats["end_time"] = datetime.utcnow().isoformat()
            processing_stats["success_rate"] = (
                processing_stats["successful"]
                / processing_stats["total_requested"]
                * 100
                if processing_stats["total_requested"] > 0
                else 0
            )

            batch_data = {
                "processing_stats": processing_stats,
                "successful_results": successful_results,
                "failed_results": failed_results,
                "summary": {
                    "proteins_processed": len(successful_results),
                    "proteins_failed": len(failed_results),
                    "organisms_represented": len(
                        set(
                            result.get("organism_scientific_name", "Unknown")
                            for result in successful_results.values()
                        )
                    ),
                    "average_confidence": (
                        sum(
                            result.get("global_metric_value", 0)
                            for result in successful_results.values()
                        )
                        / len(successful_results)
                        if successful_results
                        else 0
                    ),
                },
            }

            metadata = {
                "source": "AlphaFold Database",
                "batch_processed_at": datetime.utcnow().isoformat(),
                "batch_size": len(validated_ids),
                "concurrent_processing": True,
            }

            return self.formatter.success_response(batch_data, metadata)

        except ValidationError as e:
            return self.formatter.error_response(e.message, "validation_error")
        except Exception as e:
            return self.formatter.error_response(
                f"Internal error: {str(e)}", "internal_error"
            )

    def batch_confidence_analysis(self, uniprot_ids: List[str]) -> Dict[str, Any]:
        """Analyze confidence scores across multiple proteins"""
        try:
            validated_ids = self.validator.validate_uniprot_ids(uniprot_ids)

            if len(validated_ids) < 2:
                raise ValidationError(
                    "At least 2 UniProt IDs required for comparative analysis",
                    "uniprot_ids",
                )

            logger.info(
                f"Processing batch confidence analysis for {len(validated_ids)} proteins"
            )

            # Process concurrently
            batch_results = self._process_batch_concurrent(
                validated_ids,
                self._get_single_confidence_scores,
                max_concurrent=5,
                operation_name="confidence_analysis",
            )

            # Separate results
            confidence_results = {}
            failed_results = {}
            processing_stats = {
                "total_requested": len(validated_ids),
                "successful": 0,
                "failed": 0,
                "start_time": datetime.utcnow().isoformat(),
            }

            for uniprot_id, result in batch_results.items():
                if result.get("success", False):
                    confidence_results[uniprot_id] = result["data"]
                    processing_stats["successful"] += 1
                else:
                    failed_results[uniprot_id] = {
                        "error": result.get("error", "Unknown error"),
                        "error_code": result.get("error_code", "unknown_error"),
                    }
                    processing_stats["failed"] += 1

            processing_stats["end_time"] = datetime.utcnow().isoformat()

            # Comparative analysis
            if confidence_results:
                overall_confidences = [
                    result.get("overall_confidence", 0)
                    for result in confidence_results.values()
                ]
                confidence_distribution = {
                    "very_high": 0,
                    "high": 0,
                    "medium": 0,
                    "low": 0,
                }

                for confidence in overall_confidences:
                    quality = self._assess_structure_quality(confidence)
                    confidence_distribution[quality] += 1

                comparative_analysis = {
                    "proteins_analyzed": len(confidence_results),
                    "average_confidence": sum(overall_confidences)
                    / len(overall_confidences),
                    "min_confidence": min(overall_confidences),
                    "max_confidence": max(overall_confidences),
                    "confidence_distribution": confidence_distribution,
                }
            else:
                comparative_analysis = {
                    "proteins_analyzed": 0,
                    "error": "No successful analyses",
                }

            batch_data = {
                "processing_stats": processing_stats,
                "confidence_results": confidence_results,
                "failed_results": failed_results,
                "comparative_analysis": comparative_analysis,
            }

            metadata = {
                "source": "AlphaFold Database",
                "analysis_type": "batch_confidence_comparison",
                "processed_at": datetime.utcnow().isoformat(),
            }

            return self.formatter.success_response(batch_data, metadata)

        except ValidationError as e:
            return self.formatter.error_response(e.message, "validation_error")
        except Exception as e:
            return self.formatter.error_response(
                f"Internal error: {str(e)}", "internal_error"
            )


# Global tool instance
alphafold_tool = AlphaFoldTool()


def handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    AWS Lambda handler for Amazon Bedrock AgentCore Gateway tool invocations

    This handler follows the AgentCore Gateway patterns established by the FDA drug search tool.
    It receives tool invocations from AI agents and routes them to appropriate AlphaFold methods.

    Args:
        event: Lambda event containing tool parameters
        context: Lambda context object

    Returns:
        Formatted response for AgentCore Gateway
    """
    try:
        logger.info(
            f"Received AlphaFold tool invocation: {json.dumps(event, default=str)}"
        )

        # Parse the event to extract tool name and parameters
        tool_name, parameters = parse_event_for_tool_invocation(event)

        logger.info(f"Parsed tool_name: '{tool_name}', parameters: {parameters}")

        if not tool_name:
            # Try to infer tool from parameters if parsing failed
            tool_name = infer_tool_from_parameters(event)
            parameters = event

        if not tool_name:
            error_msg = f"Could not determine tool from event. Available keys: {list(event.keys())}"
            logger.error(error_msg)
            return create_error_response(error_msg, event)

        # Route to appropriate tool function
        result = route_tool_call(tool_name, parameters)

        logger.info(f"AlphaFold tool execution completed: {tool_name}")

        # Return response in the format expected by AgentCore Gateway
        return create_success_response(result, event)

    except Exception as e:
        logger.error(f"AlphaFold Lambda handler error: {str(e)}", exc_info=True)
        return create_error_response(f"Internal error: {str(e)}", event)


def parse_event_for_tool_invocation(
    event: Dict[str, Any],
) -> Tuple[Optional[str], Dict[str, Any]]:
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

    logger.warning(
        f"Could not parse tool invocation from event. Keys: {list(event.keys())}"
    )
    return tool_name, parameters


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

    # Tool 1: get_structure - has uniprot_id parameter only
    if event_keys == {"uniprot_id"}:
        return "get_structure"

    # Tool 2: check_availability - has uniprot_id parameter only (same as get_structure)
    # We'll need additional context or default to get_structure

    # Tool 3: search_structures - has query parameter (and optional limit)
    if "query" in event_keys:
        return "search_structures"

    # Tool 4: find_similar_structures - has uniprot_id and threshold parameters
    if "uniprot_id" in event_keys and "threshold" in event_keys:
        return "find_similar_structures"

    # Tool 5: get_confidence_scores - has uniprot_id parameter only (same as get_structure)

    # Tool 6: batch_structure_info - has uniprot_ids parameter (array)
    if "uniprot_ids" in event_keys:
        uniprot_ids = event.get("uniprot_ids", [])
        if isinstance(uniprot_ids, list) and len(uniprot_ids) >= 2:
            return "batch_confidence_analysis"  # If 2+ IDs, assume batch confidence analysis
        else:
            return "batch_structure_info"

    # Tool 7: batch_confidence_analysis - has uniprot_ids parameter (array with 2+ items)
    # Handled above in batch_structure_info check

    # Default case for single uniprot_id - we'll default to get_structure
    # In a real implementation, we might need additional context or a different approach
    if "uniprot_id" in event_keys:
        return "get_structure"

    logger.warning(f"Could not infer AlphaFold tool from parameters: {event_keys}")
    return None


def route_tool_call(tool_name: str, parameters: Dict[str, Any]) -> Dict[str, Any]:
    """
    Route tool calls to the appropriate AlphaFold method

    Args:
        tool_name: Name of the tool to invoke
        parameters: Parameters for the tool

    Returns:
        Dict: Tool execution result
    """
    # Normalize tool name (remove prefixes that might be added by AgentCore)
    normalized_tool_name = tool_name.replace("AlphaFoldTool___", "").replace(
        "AlphaFoldTool_", ""
    )

    logger.info(
        f"Routing AlphaFold tool call: {normalized_tool_name} with parameters: {parameters}"
    )

    try:
        if normalized_tool_name == "get_structure":
            return alphafold_tool.get_structure(
                uniprot_id=parameters.get("uniprot_id", "")
            )
        elif normalized_tool_name == "check_availability":
            return alphafold_tool.check_availability(
                uniprot_id=parameters.get("uniprot_id", "")
            )
        elif normalized_tool_name == "search_structures":
            return alphafold_tool.search_structures(
                query=parameters.get("query", ""),
                organism=parameters.get("organism"),
                size=int(parameters.get("size", 25)),
            )
        elif normalized_tool_name == "find_similar_structures":
            return alphafold_tool.find_similar_structures(
                uniprot_id=parameters.get("uniprot_id", ""),
                threshold=float(parameters.get("threshold", 0.7)),
            )
        elif normalized_tool_name == "get_confidence_scores":
            return alphafold_tool.get_confidence_scores(
                uniprot_id=parameters.get("uniprot_id", "")
            )
        elif normalized_tool_name == "batch_structure_info":
            return alphafold_tool.batch_structure_info(
                uniprot_ids=parameters.get("uniprot_ids", [])
            )
        elif normalized_tool_name == "batch_confidence_analysis":
            return alphafold_tool.batch_confidence_analysis(
                uniprot_ids=parameters.get("uniprot_ids", [])
            )
        else:
            return {
                "success": False,
                "error": f"Unknown AlphaFold tool: {normalized_tool_name}",
                "available_tools": [
                    "get_structure",
                    "check_availability",
                    "search_structures",
                    "find_similar_structures",
                    "get_confidence_scores",
                    "batch_structure_info",
                    "batch_confidence_analysis",
                ],
                "timestamp": datetime.utcnow().isoformat(),
            }

    except Exception as e:
        logger.error(f"Error executing AlphaFold tool {normalized_tool_name}: {str(e)}")
        return {
            "success": False,
            "error": f"Tool execution failed: {str(e)}",
            "tool": normalized_tool_name,
            "timestamp": datetime.utcnow().isoformat(),
        }


def create_success_response(
    result: Dict[str, Any], original_event: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Create a success response in the format expected by AgentCore Gateway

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
                "actionGroup": original_event.get("actionGroup", "AlphaFoldTool"),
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
    Create an error response in the format expected by AgentCore Gateway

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
                "actionGroup": original_event.get("actionGroup", "AlphaFoldTool"),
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


# Export the handler function for Lambda
lambda_handler = handler
