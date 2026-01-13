"""
STRING Protein Database Tool for Amazon Bedrock Agentcore Gateway

This Lambda function implements STRING protein database search tools that are exposed through
an Agentcore Gateway as MCP (Model Context Protocol) tools.

The function handles tool invocations from agents and returns structured responses
that agents can use for protein interaction analysis, pathway mapping, and drug target
identification workflows.
"""

import json
import os
import time
import random
import uuid
import traceback
from typing import Dict, List, Optional, Any
from datetime import datetime, timezone
import logging
from dataclasses import dataclass, asdict, field
from enum import Enum

import requests

# Structured Logging Configuration
class StructuredFormatter(logging.Formatter):
    """Custom formatter for structured JSON logging"""
    
    def format(self, record):
        # Create base log entry
        log_entry = {
            "timestamp": datetime.now(timezone.utc).isoformat() + "Z",
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno
        }
        
        # Add request context if available
        if hasattr(record, 'request_id'):
            log_entry["request_id"] = record.request_id
        if hasattr(record, 'tool_name'):
            log_entry["tool_name"] = record.tool_name
        if hasattr(record, 'operation'):
            log_entry["operation"] = record.operation
        if hasattr(record, 'duration_ms'):
            log_entry["duration_ms"] = record.duration_ms
        if hasattr(record, 'parameters'):
            log_entry["parameters"] = record.parameters
        if hasattr(record, 'response_size'):
            log_entry["response_size"] = record.response_size
        if hasattr(record, 'success'):
            log_entry["success"] = record.success
        if hasattr(record, 'error_code'):
            log_entry["error_code"] = record.error_code
        if hasattr(record, 'retry_attempt'):
            log_entry["retry_attempt"] = record.retry_attempt
        if hasattr(record, 'circuit_breaker_state'):
            log_entry["circuit_breaker_state"] = record.circuit_breaker_state
        
        # Add exception information if present
        if record.exc_info:
            log_entry["exception"] = {
                "type": record.exc_info[0].__name__,
                "message": str(record.exc_info[1]),
                "traceback": traceback.format_exception(*record.exc_info)
            }
        
        # Add extra fields from the log record
        for key, value in record.__dict__.items():
            if key not in ['name', 'msg', 'args', 'levelname', 'levelno', 'pathname', 
                          'filename', 'module', 'lineno', 'funcName', 'created', 'msecs', 
                          'relativeCreated', 'thread', 'threadName', 'processName', 'process',
                          'getMessage', 'exc_info', 'exc_text', 'stack_info', 'request_id',
                          'tool_name', 'operation', 'duration_ms', 'parameters', 'response_size',
                          'success', 'error_code', 'retry_attempt', 'circuit_breaker_state']:
                if not key.startswith('_'):
                    log_entry[key] = value
        
        return json.dumps(log_entry, default=str)

# Configure structured logging
logger = logging.getLogger(__name__)
log_level = os.environ.get("LOG_LEVEL", "INFO").upper()
logger.setLevel(getattr(logging, log_level, logging.INFO))

# Configure handler with structured formatter
if not logger.handlers:
    handler = logging.StreamHandler()
    
    # Use structured JSON logging in Lambda, simple format for local development
    if os.environ.get("AWS_LAMBDA_FUNCTION_NAME"):
        formatter = StructuredFormatter()
    else:
        formatter = logging.Formatter(
            "%(asctime)s - %(name)s - %(levelname)s - [%(funcName)s:%(lineno)d] - %(message)s"
        )
    
    handler.setFormatter(formatter)
    logger.addHandler(handler)

# Performance metrics logger
perf_logger = logging.getLogger(f"{__name__}.performance")
perf_logger.setLevel(logging.INFO)

# Error tracking logger
error_logger = logging.getLogger(f"{__name__}.errors")
error_logger.setLevel(logging.WARNING)

# Log level configuration and filtering
LOG_LEVEL_CONFIG = {
    "DEBUG": logging.DEBUG,
    "INFO": logging.INFO,
    "WARNING": logging.WARNING,
    "ERROR": logging.ERROR,
    "CRITICAL": logging.CRITICAL
}

# Configure log filtering based on environment
def configure_log_filtering():
    """Configure log filtering based on environment variables"""
    # Filter out noisy logs in production
    if os.environ.get("AWS_LAMBDA_FUNCTION_NAME"):
        # In Lambda, reduce noise from urllib3 and requests
        logging.getLogger("urllib3").setLevel(logging.WARNING)
        logging.getLogger("requests").setLevel(logging.WARNING)
        logging.getLogger("botocore").setLevel(logging.WARNING)
        
        # Enable performance logging only if explicitly requested
        if os.environ.get("ENABLE_PERFORMANCE_LOGGING", "false").lower() == "true":
            perf_logger.setLevel(logging.INFO)
        else:
            perf_logger.setLevel(logging.WARNING)
    
    # Configure custom log levels for specific operations
    operation_log_levels = {
        "search_protein_interactions": os.environ.get("LOG_LEVEL_SEARCH", log_level),
        "get_functional_enrichment": os.environ.get("LOG_LEVEL_ENRICHMENT", log_level),
        "get_network_data": os.environ.get("LOG_LEVEL_NETWORK", log_level),
        "get_protein_annotations": os.environ.get("LOG_LEVEL_ANNOTATIONS", log_level),
        "resolve_protein_identifiers": os.environ.get("LOG_LEVEL_RESOLVE", log_level)
    }
    
    return operation_log_levels

# Apply log filtering configuration
OPERATION_LOG_LEVELS = configure_log_filtering()

# Performance metrics configuration
PERFORMANCE_METRICS_CONFIG = {
    "enabled": os.environ.get("ENABLE_PERFORMANCE_METRICS", "true").lower() == "true",
    "log_slow_requests": os.environ.get("LOG_SLOW_REQUESTS", "true").lower() == "true",
    "slow_request_threshold_ms": int(os.environ.get("SLOW_REQUEST_THRESHOLD_MS", "5000")),
    "log_large_responses": os.environ.get("LOG_LARGE_RESPONSES", "true").lower() == "true",
    "large_response_threshold_bytes": int(os.environ.get("LARGE_RESPONSE_THRESHOLD_BYTES", "1048576"))  # 1MB
}

class LogContext:
    """Context manager for structured logging with request tracking"""
    
    def __init__(self, operation: str, tool_name: str = None, parameters: Dict[str, Any] = None):
        self.request_id = str(uuid.uuid4())
        self.operation = operation
        self.tool_name = tool_name or "string-protein-db"
        self.parameters = self._sanitize_parameters(parameters or {})
        self.start_time = time.time()
        self.success = False
        self.error_code = None
        self.response_size = 0
        
    def _sanitize_parameters(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Sanitize parameters for logging (remove sensitive data, limit size)"""
        sanitized = {}
        for key, value in params.items():
            if isinstance(value, (str, int, float, bool)):
                # Truncate long strings
                if isinstance(value, str) and len(value) > 200:
                    sanitized[key] = value[:200] + "..."
                else:
                    sanitized[key] = value
            elif isinstance(value, list):
                # Limit list size and truncate items
                if len(value) > 10:
                    sanitized[key] = value[:10] + ["..."]
                else:
                    sanitized[key] = [str(item)[:50] + "..." if isinstance(item, str) and len(str(item)) > 50 else item for item in value]
            else:
                sanitized[key] = str(value)[:100] + "..." if len(str(value)) > 100 else str(value)
        return sanitized
    
    def __enter__(self):
        logger.info(
            f"Starting {self.operation}",
            extra={
                "request_id": self.request_id,
                "tool_name": self.tool_name,
                "operation": self.operation,
                "parameters": self.parameters
            }
        )
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        duration_ms = round((time.time() - self.start_time) * 1000, 2)
        
        if exc_type is None:
            self.success = True
            logger.info(
                f"Completed {self.operation}",
                extra={
                    "request_id": self.request_id,
                    "tool_name": self.tool_name,
                    "operation": self.operation,
                    "duration_ms": duration_ms,
                    "success": True,
                    "response_size": self.response_size
                }
            )
            
            # Log performance metrics if enabled
            if PERFORMANCE_METRICS_CONFIG["enabled"]:
                # Check if this is a slow request
                is_slow = (PERFORMANCE_METRICS_CONFIG["log_slow_requests"] and 
                          duration_ms > PERFORMANCE_METRICS_CONFIG["slow_request_threshold_ms"])
                
                # Check if this is a large response
                is_large = (PERFORMANCE_METRICS_CONFIG["log_large_responses"] and 
                           self.response_size > PERFORMANCE_METRICS_CONFIG["large_response_threshold_bytes"])
                
                # Always log performance metrics, but mark slow/large requests
                perf_logger.info(
                    f"Performance: {self.operation}",
                    extra={
                        "request_id": self.request_id,
                        "tool_name": self.tool_name,
                        "operation": self.operation,
                        "duration_ms": duration_ms,
                        "response_size": self.response_size,
                        "parameters_count": len(self.parameters),
                        "is_slow_request": is_slow,
                        "is_large_response": is_large,
                        "performance_category": "slow" if is_slow else "large" if is_large else "normal"
                    }
                )
                
                # Log additional details for slow or large requests
                if is_slow or is_large:
                    perf_logger.warning(
                        f"Performance alert: {self.operation} - {'slow' if is_slow else ''}{'large' if is_large else ''}",
                        extra={
                            "request_id": self.request_id,
                            "tool_name": self.tool_name,
                            "operation": self.operation,
                            "duration_ms": duration_ms,
                            "response_size": self.response_size,
                            "threshold_exceeded": "duration" if is_slow else "size" if is_large else "both",
                            "duration_threshold_ms": PERFORMANCE_METRICS_CONFIG["slow_request_threshold_ms"],
                            "size_threshold_bytes": PERFORMANCE_METRICS_CONFIG["large_response_threshold_bytes"]
                        }
                    )
        else:
            self.success = False
            error_logger.error(
                f"Failed {self.operation}: {exc_val}",
                extra={
                    "request_id": self.request_id,
                    "tool_name": self.tool_name,
                    "operation": self.operation,
                    "duration_ms": duration_ms,
                    "success": False,
                    "error_code": self.error_code,
                    "exception_type": exc_type.__name__ if exc_type else None
                },
                exc_info=True
            )
    
    def set_error_code(self, error_code: str):
        """Set error code for logging"""
        self.error_code = error_code
    
    def set_response_size(self, size: int):
        """Set response size for performance logging"""
        self.response_size = size
    
    def log_info(self, message: str, **kwargs):
        """Log info message with context"""
        logger.info(
            message,
            extra={
                "request_id": self.request_id,
                "tool_name": self.tool_name,
                "operation": self.operation,
                **kwargs
            }
        )
    
    def log_warning(self, message: str, **kwargs):
        """Log warning message with context"""
        logger.warning(
            message,
            extra={
                "request_id": self.request_id,
                "tool_name": self.tool_name,
                "operation": self.operation,
                **kwargs
            }
        )
    
    def log_error(self, message: str, **kwargs):
        """Log error message with context"""
        error_logger.error(
            message,
            extra={
                "request_id": self.request_id,
                "tool_name": self.tool_name,
                "operation": self.operation,
                **kwargs
            }
        )

# STRING API Configuration - Use environment variables for flexibility
STRING_BASE_URL = os.environ.get(
    "STRING_API_BASE_URL", "https://string-db.org/api"
)
DEFAULT_LIMIT = 10
MAX_LIMIT = 100
DEFAULT_SPECIES = 9606  # Homo sapiens

# Request timeout configuration
REQUEST_TIMEOUT = int(os.environ.get("REQUEST_TIMEOUT", "30"))
MAX_RETRIES = int(os.environ.get("MAX_RETRIES", "3"))

# Validation constants
MAX_PROTEINS_PER_REQUEST = 50
MIN_PROTEINS_FOR_ENRICHMENT = 2
MAX_IDENTIFIER_LENGTH = 100
SUPPORTED_SPECIES = {
    9606: "Homo sapiens",
    10090: "Mus musculus", 
    10116: "Rattus norvegicus",
    7227: "Drosophila melanogaster",
    6239: "Caenorhabditis elegans",
    7955: "Danio rerio",
    3702: "Arabidopsis thaliana",
    4932: "Saccharomyces cerevisiae",
    511145: "Escherichia coli str. K-12 substr. MG1655"
}

# Validation error codes
class ValidationError:
    EMPTY_INPUT = "EMPTY_INPUT"
    INVALID_PROTEIN_FORMAT = "INVALID_PROTEIN_FORMAT"
    INVALID_SPECIES = "INVALID_SPECIES"
    INVALID_LIMIT = "INVALID_LIMIT"
    TOO_MANY_PROTEINS = "TOO_MANY_PROTEINS"
    TOO_FEW_PROTEINS = "TOO_FEW_PROTEINS"
    INVALID_NETWORK_TYPE = "INVALID_NETWORK_TYPE"
    IDENTIFIER_TOO_LONG = "IDENTIFIER_TOO_LONG"
    INVALID_PARAMETER_TYPE = "INVALID_PARAMETER_TYPE"

# API error codes
class APIError:
    RATE_LIMITED = "RATE_LIMITED"
    TIMEOUT = "TIMEOUT"
    CONNECTION_ERROR = "CONNECTION_ERROR"
    SERVER_ERROR = "SERVER_ERROR"
    SERVICE_UNAVAILABLE = "SERVICE_UNAVAILABLE"
    CIRCUIT_BREAKER_OPEN = "CIRCUIT_BREAKER_OPEN"
    MAX_RETRIES_EXCEEDED = "MAX_RETRIES_EXCEEDED"
    PARTIAL_FAILURE = "PARTIAL_FAILURE"

# Circuit breaker states
class CircuitBreakerState(Enum):
    CLOSED = "closed"
    OPEN = "open"
    HALF_OPEN = "half_open"

# Retry configuration
RETRY_CONFIG = {
    "max_retries": int(os.environ.get("MAX_RETRIES", "3")),
    "base_delay": float(os.environ.get("RETRY_BASE_DELAY", "1.0")),
    "max_delay": float(os.environ.get("RETRY_MAX_DELAY", "60.0")),
    "exponential_base": float(os.environ.get("RETRY_EXPONENTIAL_BASE", "2.0")),
    "jitter": bool(os.environ.get("RETRY_JITTER", "true").lower() == "true")
}

# Circuit breaker configuration
CIRCUIT_BREAKER_CONFIG = {
    "failure_threshold": int(os.environ.get("CB_FAILURE_THRESHOLD", "5")),
    "recovery_timeout": int(os.environ.get("CB_RECOVERY_TIMEOUT", "60")),
    "expected_exception": requests.exceptions.RequestException
}


# Data Models for Structured Responses
@dataclass
class ProteinInfo:
    """Represents basic protein information"""
    string_id: str
    preferred_name: str
    species: int
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization"""
        return asdict(self)


@dataclass
class ProteinInteraction:
    """Represents a protein-protein interaction"""
    protein_a: ProteinInfo
    protein_b: ProteinInfo
    confidence_score: float
    evidence_types: List[str]
    evidence_scores: Dict[str, float]
    interaction_type: str = "protein_protein_interaction"
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization"""
        return {
            "protein_a": self.protein_a.to_dict(),
            "protein_b": self.protein_b.to_dict(),
            "confidence_score": self.confidence_score,
            "evidence_types": self.evidence_types,
            "evidence_scores": self.evidence_scores,
            "interaction_type": self.interaction_type
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'ProteinInteraction':
        """Create from dictionary"""
        return cls(
            protein_a=ProteinInfo(**data["protein_a"]),
            protein_b=ProteinInfo(**data["protein_b"]),
            confidence_score=data["confidence_score"],
            evidence_types=data["evidence_types"],
            evidence_scores=data["evidence_scores"],
            interaction_type=data.get("interaction_type", "protein_protein_interaction")
        )


@dataclass
class EnrichmentResult:
    """Represents a functional enrichment result"""
    term_id: str
    term_name: str
    category: str
    enrichment_type: str
    p_value: float
    fdr: float
    number_of_genes: int
    number_of_genes_in_background: int
    input_genes: List[str]
    preferred_names: List[str]
    species: int
    is_significant: bool = field(init=False)
    
    def __post_init__(self):
        """Calculate derived fields after initialization"""
        self.is_significant = self.fdr < 0.05
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization"""
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'EnrichmentResult':
        """Create from dictionary"""
        return cls(
            term_id=data["term_id"],
            term_name=data["term_name"],
            category=data["category"],
            enrichment_type=data["enrichment_type"],
            p_value=data["p_value"],
            fdr=data["fdr"],
            number_of_genes=data["number_of_genes"],
            number_of_genes_in_background=data["number_of_genes_in_background"],
            input_genes=data["input_genes"],
            preferred_names=data["preferred_names"],
            species=data["species"]
        )


@dataclass
class NetworkNode:
    """Represents a node in a protein interaction network"""
    id: str
    name: str
    string_id: str
    species: int
    degree: int = 0
    is_query_protein: bool = False
    annotation: str = ""
    identifier_type: str = ""
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization"""
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'NetworkNode':
        """Create from dictionary"""
        return cls(**data)


@dataclass
class NetworkEdge:
    """Represents an edge in a protein interaction network"""
    source: str
    target: str
    source_string_id: str
    target_string_id: str
    confidence: float
    weight: float
    interaction_type: str = "protein_protein_interaction"
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization"""
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'NetworkEdge':
        """Create from dictionary"""
        return cls(**data)


@dataclass
class GOTerm:
    """Represents a Gene Ontology term"""
    term_id: str
    term_name: str
    category: str
    p_value: float
    fdr: float
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization"""
        return asdict(self)


@dataclass
class Pathway:
    """Represents a biological pathway"""
    pathway_id: str
    pathway_name: str
    p_value: float
    fdr: float
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization"""
        return asdict(self)


@dataclass
class ProteinAnnotation:
    """Represents comprehensive protein annotation data"""
    input_identifier: str
    preferred_name: str
    string_id: str
    species: int
    identifier_type: str
    description: str
    full_annotation: str
    functional_domains: List[str] = field(default_factory=list)
    subcellular_localization: List[str] = field(default_factory=list)
    biological_processes: List[str] = field(default_factory=list)
    molecular_functions: List[str] = field(default_factory=list)
    protein_families: List[str] = field(default_factory=list)
    keywords: List[str] = field(default_factory=list)
    go_terms: List[GOTerm] = field(default_factory=list)
    pathways: List[Pathway] = field(default_factory=list)
    processes: List[str] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization"""
        return {
            "input_identifier": self.input_identifier,
            "preferred_name": self.preferred_name,
            "string_id": self.string_id,
            "species": self.species,
            "identifier_type": self.identifier_type,
            "description": self.description,
            "full_annotation": self.full_annotation,
            "functional_domains": self.functional_domains,
            "subcellular_localization": self.subcellular_localization,
            "biological_processes": self.biological_processes,
            "molecular_functions": self.molecular_functions,
            "protein_families": self.protein_families,
            "keywords": self.keywords,
            "go_terms": [term.to_dict() for term in self.go_terms],
            "pathways": [pathway.to_dict() for pathway in self.pathways],
            "processes": self.processes
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'ProteinAnnotation':
        """Create from dictionary"""
        go_terms = [GOTerm(**term) for term in data.get("go_terms", [])]
        pathways = [Pathway(**pathway) for pathway in data.get("pathways", [])]
        
        return cls(
            input_identifier=data["input_identifier"],
            preferred_name=data["preferred_name"],
            string_id=data["string_id"],
            species=data["species"],
            identifier_type=data["identifier_type"],
            description=data["description"],
            full_annotation=data["full_annotation"],
            functional_domains=data.get("functional_domains", []),
            subcellular_localization=data.get("subcellular_localization", []),
            biological_processes=data.get("biological_processes", []),
            molecular_functions=data.get("molecular_functions", []),
            protein_families=data.get("protein_families", []),
            keywords=data.get("keywords", []),
            go_terms=go_terms,
            pathways=pathways,
            processes=data.get("processes", [])
        )


@dataclass
class ResponseMetadata:
    """Standardized metadata for all API responses"""
    timestamp: str
    api_endpoint: str
    species: Optional[int] = None
    query_parameters: Dict[str, Any] = field(default_factory=dict)
    api_version: str = "string-db-v11.5"
    tool_version: str = "1.0.0"
    rate_limit_info: Optional[Dict[str, Any]] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization"""
        result = asdict(self)
        # Remove None values for cleaner output
        return {k: v for k, v in result.items() if v is not None}


@dataclass
class ErrorInfo:
    """Standardized error information"""
    code: str
    message: str
    details: Optional[Dict[str, Any]] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization"""
        result = asdict(self)
        return {k: v for k, v in result.items() if v is not None}


@dataclass
class StringAPIResponse:
    """Base response model for all STRING API calls"""
    success: bool
    data: Optional[Dict[str, Any]] = None
    metadata: Optional[ResponseMetadata] = None
    error: Optional[ErrorInfo] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization"""
        result = {
            "success": self.success
        }
        
        if self.data is not None:
            result["data"] = self.data
        
        if self.metadata is not None:
            result["metadata"] = self.metadata.to_dict()
        
        if self.error is not None:
            result["error"] = self.error.to_dict()
        
        return result
    
    def to_json(self) -> str:
        """Convert to JSON string"""
        return json.dumps(self.to_dict(), default=str, indent=2)
    
    @classmethod
    def success_response(
        cls, 
        data: Dict[str, Any], 
        metadata: ResponseMetadata
    ) -> 'StringAPIResponse':
        """Create a success response"""
        return cls(success=True, data=data, metadata=metadata)
    
    @classmethod
    def error_response(
        cls, 
        error: ErrorInfo, 
        metadata: Optional[ResponseMetadata] = None
    ) -> 'StringAPIResponse':
        """Create an error response"""
        return cls(success=False, error=error, metadata=metadata)


# Circuit Breaker Implementation

class CircuitBreaker:
    """
    Circuit breaker pattern implementation for API resilience
    """
    
    def __init__(self, failure_threshold: int = 5, recovery_timeout: int = 60):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.failure_count = 0
        self.last_failure_time = None
        self.state = CircuitBreakerState.CLOSED
        
    def call(self, func, *args, **kwargs):
        """
        Execute function with circuit breaker protection
        
        Args:
            func: Function to execute
            *args: Function arguments
            **kwargs: Function keyword arguments
            
        Returns:
            Function result
            
        Raises:
            CircuitBreakerOpenError: When circuit breaker is open
        """
        if self.state == CircuitBreakerState.OPEN:
            if self._should_attempt_reset():
                self.state = CircuitBreakerState.HALF_OPEN
            else:
                raise CircuitBreakerOpenError("Circuit breaker is open")
        
        try:
            result = func(*args, **kwargs)
            self._on_success()
            return result
        except Exception as e:
            self._on_failure()
            raise e
    
    def _should_attempt_reset(self) -> bool:
        """Check if enough time has passed to attempt reset"""
        if self.last_failure_time is None:
            return True
        # Use time.time() for consistency with the test
        if isinstance(self.last_failure_time, datetime):
            last_failure_timestamp = self.last_failure_time.timestamp()
        else:
            last_failure_timestamp = self.last_failure_time
        return (time.time() - last_failure_timestamp) >= self.recovery_timeout
    
    def _on_success(self):
        """Handle successful call"""
        self.failure_count = 0
        self.state = CircuitBreakerState.CLOSED
    
    def _on_failure(self):
        """Handle failed call"""
        self.failure_count += 1
        self.last_failure_time = time.time()
        
        if self.failure_count >= self.failure_threshold:
            self.state = CircuitBreakerState.OPEN


class CircuitBreakerOpenError(Exception):
    """Exception raised when circuit breaker is open"""
    pass


class RetryHandler:
    """
    Advanced retry handler with exponential backoff and jitter
    """
    
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or RETRY_CONFIG
        
    def retry_with_backoff(self, func, *args, **kwargs):
        """
        Execute function with exponential backoff retry
        
        Args:
            func: Function to execute
            *args: Function arguments
            **kwargs: Function keyword arguments
            
        Returns:
            Function result
            
        Raises:
            MaxRetriesExceededError: When max retries exceeded
        """
        last_exception = None
        
        for attempt in range(self.config["max_retries"] + 1):
            try:
                return func(*args, **kwargs)
            except requests.exceptions.RequestException as e:
                last_exception = e
                
                # If this was the last attempt, break to raise MaxRetriesExceededError
                if attempt >= self.config["max_retries"]:
                    break
                
                # Don't retry on certain errors (only check this if we have more attempts)
                if not self._should_retry(e, attempt):
                    raise e
                
                # Calculate delay for next attempt
                delay = self._calculate_delay(attempt)
                
                # Log retry attempt with structured logging
                logger.warning(
                    f"Request failed (attempt {attempt + 1}), retrying in {delay:.2f}s: {str(e)}",
                    extra={
                        "retry_attempt": attempt + 1,
                        "max_retries": self.config["max_retries"],
                        "delay_seconds": delay,
                        "exception_type": type(e).__name__,
                        "status_code": getattr(e.response, 'status_code', None) if hasattr(e, 'response') else None
                    }
                )
                time.sleep(delay)
        
        # All retries exhausted
        raise MaxRetriesExceededError(f"Max retries ({self.config['max_retries']}) exceeded") from last_exception
    
    def _should_retry(self, exception: Exception, attempt: int) -> bool:
        """
        Determine if request should be retried based on exception type
        
        Args:
            exception: The exception that occurred
            attempt: Current attempt number
            
        Returns:
            True if should retry, False otherwise
        """
        # Don't retry if we've reached max attempts
        if attempt >= self.config["max_retries"]:
            return False
        
        # Retry on specific HTTP status codes
        if hasattr(exception, 'response') and exception.response is not None:
            status_code = exception.response.status_code
            # Retry on server errors and rate limiting
            if status_code in [429, 500, 502, 503, 504]:
                return True
            # Don't retry on client errors (4xx except 429)
            if 400 <= status_code < 500:
                return False
        
        # Retry on connection errors, timeouts
        if isinstance(exception, (
            requests.exceptions.ConnectionError,
            requests.exceptions.Timeout,
            requests.exceptions.ConnectTimeout,
            requests.exceptions.ReadTimeout
        )):
            return True
        
        return False
    
    def _calculate_delay(self, attempt: int) -> float:
        """
        Calculate delay for exponential backoff with jitter
        
        Args:
            attempt: Current attempt number (0-based)
            
        Returns:
            Delay in seconds
        """
        # Exponential backoff: base_delay * (exponential_base ^ attempt)
        delay = self.config["base_delay"] * (self.config["exponential_base"] ** attempt)
        
        # Cap at max delay
        delay = min(delay, self.config["max_delay"])
        
        # Add jitter to avoid thundering herd
        if self.config["jitter"]:
            jitter = random.uniform(0.1, 0.3) * delay
            delay += jitter
        
        return delay


class MaxRetriesExceededError(Exception):
    """Exception raised when maximum retries are exceeded"""
    pass


class APIRateLimiter:
    """
    Rate limiter to respect API limits
    """
    
    def __init__(self, requests_per_second: float = 1.0):
        self.requests_per_second = requests_per_second
        self.min_interval = 1.0 / requests_per_second
        self.last_request_time = 0
    
    def wait_if_needed(self):
        """Wait if necessary to respect rate limits"""
        current_time = time.time()
        time_since_last = current_time - self.last_request_time
        
        if time_since_last < self.min_interval:
            sleep_time = self.min_interval - time_since_last
            logger.debug(f"Rate limiting: sleeping for {sleep_time:.2f}s")
            time.sleep(sleep_time)
        
        self.last_request_time = time.time()


# Input Validation Functions

def validate_protein_identifiers(proteins: Any, context: str = "proteins") -> Dict[str, Any]:
    """
    Validate and sanitize protein identifier input
    
    Args:
        proteins: Input protein identifiers (should be list of strings)
        context: Context for error messages (e.g., "proteins", "identifiers")
    
    Returns:
        Dict with validation result: {"valid": bool, "cleaned": List[str], "error": Optional[str]}
    """
    # Check if input is provided
    if proteins is None:
        return {
            "valid": False,
            "cleaned": [],
            "error": f"No {context} provided",
            "error_code": ValidationError.EMPTY_INPUT
        }
    
    # Check if input is a list
    if not isinstance(proteins, list):
        return {
            "valid": False,
            "cleaned": [],
            "error": f"{context.title()} must be provided as a list, got {type(proteins).__name__}",
            "error_code": ValidationError.INVALID_PARAMETER_TYPE,
            "provided_type": type(proteins).__name__,
            "expected_type": "list"
        }
    
    # Check if list is empty
    if len(proteins) == 0:
        return {
            "valid": False,
            "cleaned": [],
            "error": f"Empty {context} list provided",
            "error_code": ValidationError.EMPTY_INPUT
        }
    
    # Clean and validate individual identifiers
    cleaned_proteins = []
    invalid_proteins = []
    has_non_string_items = False
    
    for i, protein in enumerate(proteins):
        # Check if protein is a string
        if not isinstance(protein, str):
            has_non_string_items = True
            invalid_proteins.append({
                "index": i,
                "value": protein,
                "reason": f"Must be string, got {type(protein).__name__}"
            })
            continue
        
        # Clean whitespace
        cleaned_protein = protein.strip()
        
        # Check if empty after cleaning
        if not cleaned_protein:
            invalid_proteins.append({
                "index": i,
                "value": protein,
                "reason": "Empty or whitespace-only identifier"
            })
            continue
        
        # Check length
        if len(cleaned_protein) > MAX_IDENTIFIER_LENGTH:
            invalid_proteins.append({
                "index": i,
                "value": protein,
                "reason": f"Identifier too long (max {MAX_IDENTIFIER_LENGTH} characters)"
            })
            continue
        
        # Check for valid characters (alphanumeric, underscore, hyphen, dot, colon)
        import re
        if not re.match(r'^[A-Za-z0-9_\-\.:\|]+$', cleaned_protein):
            invalid_proteins.append({
                "index": i,
                "value": protein,
                "reason": "Contains invalid characters (only alphanumeric, _, -, ., :, | allowed)"
            })
            continue
        
        cleaned_proteins.append(cleaned_protein)
    
    # Check if we have any valid proteins after cleaning
    if not cleaned_proteins:
        error_details = {
            "total_input": len(proteins),
            "invalid_identifiers": invalid_proteins[:5]  # Show first 5 invalid ones
        }
        
        # If we have non-string items, return INVALID_PARAMETER_TYPE
        if has_non_string_items:
            return {
                "valid": False,
                "cleaned": [],
                "error": f"{context.title()} must contain only strings, found non-string items",
                "error_code": ValidationError.INVALID_PARAMETER_TYPE,
                "details": error_details
            }
        else:
            return {
                "valid": False,
                "cleaned": [],
                "error": f"No valid {context} provided after validation",
                "error_code": ValidationError.INVALID_PROTEIN_FORMAT,
                "details": error_details
            }
    
    # Check maximum number of proteins
    if len(cleaned_proteins) > MAX_PROTEINS_PER_REQUEST:
        return {
            "valid": False,
            "cleaned": cleaned_proteins[:MAX_PROTEINS_PER_REQUEST],
            "error": f"Too many {context} provided. Maximum {MAX_PROTEINS_PER_REQUEST} allowed, got {len(cleaned_proteins)}",
            "error_code": ValidationError.TOO_MANY_PROTEINS,
            "provided_count": len(cleaned_proteins),
            "max_allowed": MAX_PROTEINS_PER_REQUEST
        }
    
    # Return successful validation
    result = {
        "valid": True,
        "cleaned": cleaned_proteins,
        "error": None
    }
    
    # Add warnings if some proteins were invalid
    if invalid_proteins:
        result["warnings"] = {
            "invalid_identifiers": invalid_proteins[:5],  # Show first 5
            "total_invalid": len(invalid_proteins),
            "total_valid": len(cleaned_proteins)
        }
    
    return result


def validate_species(species: Any) -> Dict[str, Any]:
    """
    Validate species parameter
    
    Args:
        species: Species identifier (should be integer NCBI taxonomy ID)
    
    Returns:
        Dict with validation result: {"valid": bool, "species": int, "error": Optional[str]}
    """
    # Handle None/missing species (use default)
    if species is None:
        return {
            "valid": True,
            "species": DEFAULT_SPECIES,
            "error": None,
            "used_default": True
        }
    
    # Try to convert to integer
    try:
        species_int = int(species)
    except (ValueError, TypeError):
        return {
            "valid": False,
            "species": DEFAULT_SPECIES,
            "error": f"Species must be an integer NCBI taxonomy ID, got {type(species).__name__}: {species}",
            "error_code": ValidationError.INVALID_SPECIES,
            "provided_value": species,
            "expected_type": "integer",
            "supported_species": list(SUPPORTED_SPECIES.keys())
        }
    
    # Check if species is positive
    if species_int <= 0:
        return {
            "valid": False,
            "species": DEFAULT_SPECIES,
            "error": f"Species ID must be positive, got {species_int}",
            "error_code": ValidationError.INVALID_SPECIES,
            "provided_value": species_int,
            "supported_species": list(SUPPORTED_SPECIES.keys())
        }
    
    # Check if species is in our supported list (warning, not error)
    result = {
        "valid": True,
        "species": species_int,
        "error": None
    }
    
    if species_int not in SUPPORTED_SPECIES:
        result["warning"] = f"Species {species_int} not in commonly supported list. Results may vary."
        result["supported_species"] = list(SUPPORTED_SPECIES.keys())
    
    return result


def validate_limit(limit: Any) -> Dict[str, Any]:
    """
    Validate limit parameter
    
    Args:
        limit: Limit value (should be positive integer)
    
    Returns:
        Dict with validation result: {"valid": bool, "limit": int, "error": Optional[str]}
    """
    # Handle None/missing limit (use default)
    if limit is None:
        return {
            "valid": True,
            "limit": DEFAULT_LIMIT,
            "error": None,
            "used_default": True
        }
    
    # Try to convert to integer
    try:
        limit_int = int(limit)
    except (ValueError, TypeError):
        return {
            "valid": False,
            "limit": DEFAULT_LIMIT,
            "error": f"Limit must be an integer, got {type(limit).__name__}: {limit}",
            "error_code": ValidationError.INVALID_LIMIT,
            "provided_value": limit,
            "expected_type": "integer"
        }
    
    # Check if limit is positive
    if limit_int <= 0:
        return {
            "valid": False,
            "limit": DEFAULT_LIMIT,
            "error": f"Limit must be positive, got {limit_int}",
            "error_code": ValidationError.INVALID_LIMIT,
            "provided_value": limit_int,
            "min_value": 1
        }
    
    # Constrain to maximum limit
    constrained_limit = min(limit_int, MAX_LIMIT)
    
    result = {
        "valid": True,
        "limit": constrained_limit,
        "error": None
    }
    
    # Add warning if limit was constrained
    if constrained_limit != limit_int:
        result["warning"] = f"Limit constrained from {limit_int} to {constrained_limit} (max allowed: {MAX_LIMIT})"
        result["original_limit"] = limit_int
        result["max_allowed"] = MAX_LIMIT
    
    return result


def validate_network_type(network_type: Any) -> Dict[str, Any]:
    """
    Validate network_type parameter
    
    Args:
        network_type: Network type (should be string)
    
    Returns:
        Dict with validation result: {"valid": bool, "network_type": str, "error": Optional[str]}
    """
    # Valid network types for STRING
    valid_types = ["functional", "physical", "all"]
    default_type = "functional"
    
    # Handle None/missing network_type (use default)
    if network_type is None:
        return {
            "valid": True,
            "network_type": default_type,
            "error": None,
            "used_default": True
        }
    
    # Check if network_type is a string
    if not isinstance(network_type, str):
        return {
            "valid": False,
            "network_type": default_type,
            "error": f"Network type must be a string, got {type(network_type).__name__}: {network_type}",
            "error_code": ValidationError.INVALID_NETWORK_TYPE,
            "provided_value": network_type,
            "expected_type": "string",
            "valid_types": valid_types
        }
    
    # Clean and validate
    cleaned_type = network_type.strip().lower()
    
    if not cleaned_type:
        return {
            "valid": False,
            "network_type": default_type,
            "error": "Network type cannot be empty",
            "error_code": ValidationError.INVALID_NETWORK_TYPE,
            "valid_types": valid_types
        }
    
    if cleaned_type not in valid_types:
        return {
            "valid": False,
            "network_type": default_type,
            "error": f"Invalid network type '{network_type}'. Must be one of: {', '.join(valid_types)}",
            "error_code": ValidationError.INVALID_NETWORK_TYPE,
            "provided_value": network_type,
            "valid_types": valid_types
        }
    
    return {
        "valid": True,
        "network_type": cleaned_type,
        "error": None
    }


def validate_enrichment_proteins(proteins: Any) -> Dict[str, Any]:
    """
    Validate proteins for enrichment analysis (requires minimum number)
    
    Args:
        proteins: Input protein identifiers
    
    Returns:
        Dict with validation result
    """
    # First do standard protein validation
    validation_result = validate_protein_identifiers(proteins, "proteins")
    
    if not validation_result["valid"]:
        return validation_result
    
    # Check minimum proteins for enrichment
    cleaned_proteins = validation_result["cleaned"]
    if len(cleaned_proteins) < MIN_PROTEINS_FOR_ENRICHMENT:
        return {
            "valid": False,
            "cleaned": cleaned_proteins,
            "error": f"Enrichment analysis requires at least {MIN_PROTEINS_FOR_ENRICHMENT} proteins, got {len(cleaned_proteins)}",
            "error_code": ValidationError.TOO_FEW_PROTEINS,
            "provided_count": len(cleaned_proteins),
            "min_required": MIN_PROTEINS_FOR_ENRICHMENT
        }
    
    return validation_result


class StringProteinDBTool:
    """STRING Protein Database Tool for Agentcore Gateway"""

    def __init__(self):
        self.base_url = STRING_BASE_URL
        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": "Target-ID-Platform-Agentcore/1.0",
                "Accept": "application/json",
                "Accept-Encoding": "gzip, deflate",
            }
        )

        # Initialize advanced error handling components
        self.circuit_breaker = CircuitBreaker(
            failure_threshold=CIRCUIT_BREAKER_CONFIG["failure_threshold"],
            recovery_timeout=CIRCUIT_BREAKER_CONFIG["recovery_timeout"]
        )
        self.retry_handler = RetryHandler(RETRY_CONFIG)
        self.rate_limiter = APIRateLimiter(requests_per_second=1.0)  # STRING API limit
        
        # Configure basic retry strategy for the session (as fallback)
        from requests.adapters import HTTPAdapter
        from urllib3.util.retry import Retry

        retry_strategy = Retry(
            total=0,  # Disable urllib3 retries, we handle them manually
            backoff_factor=1,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["GET", "POST"],
        )

        adapter = HTTPAdapter(max_retries=retry_strategy)
        self.session.mount("http://", adapter)
        self.session.mount("https://", adapter)
        
        # Track API health metrics
        self.api_metrics = {
            "total_requests": 0,
            "successful_requests": 0,
            "failed_requests": 0,
            "rate_limited_requests": 0,
            "circuit_breaker_trips": 0,
            "last_success_time": None,
            "last_failure_time": None
        }

    def _make_resilient_request(self, url: str, params: Dict[str, Any], method: str = "POST", log_context: LogContext = None) -> requests.Response:
        """
        Make a resilient API request with circuit breaker, retry logic, and rate limiting
        
        Args:
            url: API endpoint URL
            params: Request parameters
            method: HTTP method (GET or POST)
            log_context: Logging context for structured logging
            
        Returns:
            Response object
            
        Raises:
            Various request exceptions with enhanced error information
        """
        request_start_time = time.time()
        
        def _make_request():
            # Apply rate limiting
            self.rate_limiter.wait_if_needed()
            
            # Track request
            self.api_metrics["total_requests"] += 1
            
            if log_context:
                log_context.log_info(
                    f"Making {method} request to STRING API",
                    url=url,
                    method=method,
                    param_count=len(params),
                    circuit_breaker_state=self.circuit_breaker.state.value
                )
            
            # Make the actual request
            if method.upper() == "GET":
                response = self.session.get(url, params=params, timeout=REQUEST_TIMEOUT)
            else:
                response = self.session.post(url, data=params, timeout=REQUEST_TIMEOUT)
            
            # Log response details
            if log_context:
                log_context.log_info(
                    "Received response from STRING API",
                    status_code=response.status_code,
                    response_size=len(response.content),
                    content_type=response.headers.get('Content-Type', 'unknown')
                )
            
            # Check for rate limiting
            if response.status_code == 429:
                self.api_metrics["rate_limited_requests"] += 1
                # Extract retry-after header if available
                retry_after = response.headers.get('Retry-After')
                if retry_after:
                    try:
                        wait_time = int(retry_after)
                        if log_context:
                            log_context.log_warning(
                                f"Rate limited by API, waiting {wait_time}s",
                                retry_after=wait_time,
                                status_code=429
                            )
                        time.sleep(wait_time)
                    except ValueError:
                        pass
                raise requests.exceptions.HTTPError(f"Rate limited (429): {response.text}", response=response)
            
            # Raise for other HTTP errors
            response.raise_for_status()
            
            # Track success
            self.api_metrics["successful_requests"] += 1
            self.api_metrics["last_success_time"] = datetime.now(timezone.utc)
            
            # Set response size in log context
            if log_context:
                log_context.set_response_size(len(response.content))
            
            return response
        
        try:
            # Use circuit breaker and retry handler
            return self.circuit_breaker.call(
                self.retry_handler.retry_with_backoff,
                _make_request
            )
        
        except CircuitBreakerOpenError as e:
            self.api_metrics["circuit_breaker_trips"] += 1
            if log_context:
                log_context.set_error_code(APIError.CIRCUIT_BREAKER_OPEN)
                log_context.log_error(
                    f"Circuit breaker is open: {str(e)}",
                    circuit_breaker_state="open",
                    failure_count=self.circuit_breaker.failure_count
                )
            raise requests.exceptions.ConnectionError(f"Service temporarily unavailable: {str(e)}")
        
        except MaxRetriesExceededError as e:
            self.api_metrics["failed_requests"] += 1
            self.api_metrics["last_failure_time"] = datetime.now(timezone.utc)
            if log_context:
                log_context.set_error_code(APIError.MAX_RETRIES_EXCEEDED)
                log_context.log_error(
                    f"Max retries exceeded: {str(e)}",
                    max_retries=RETRY_CONFIG["max_retries"],
                    total_duration_ms=round((time.time() - request_start_time) * 1000, 2)
                )
            # Re-raise the original exception to preserve error type
            if hasattr(e, '__cause__'):
                raise e.__cause__
            raise requests.exceptions.RetryError(f"Max retries exceeded: {str(e)}")
        
        except Exception as e:
            self.api_metrics["failed_requests"] += 1
            self.api_metrics["last_failure_time"] = datetime.now(timezone.utc)
            if log_context:
                log_context.set_error_code(APIError.CONNECTION_ERROR)
                log_context.log_error(
                    f"Request failed: {str(e)}",
                    exception_type=type(e).__name__,
                    url=url,
                    method=method
                )
            raise

    def _handle_partial_failure(self, results: List[Any], total_expected: int, operation: str) -> Dict[str, Any]:
        """
        Handle partial failures gracefully by returning available data with warnings
        
        Args:
            results: List of successful results
            total_expected: Total number of expected results
            operation: Name of the operation for logging
            
        Returns:
            Dict with partial results and warnings
        """
        success_rate = len(results) / total_expected if total_expected > 0 else 0
        
        if success_rate == 0:
            return {
                "success": False,
                "error": f"Complete failure: No {operation} results available",
                "error_code": APIError.PARTIAL_FAILURE,
                "partial_data": None,
                "success_rate": 0
            }
        
        elif success_rate < 1.0:
            logger.warning(f"Partial failure in {operation}: {len(results)}/{total_expected} successful")
            return {
                "success": True,
                "data": results,
                "warnings": [
                    f"Partial failure: Only {len(results)} of {total_expected} {operation} completed successfully",
                    f"Success rate: {success_rate:.1%}"
                ],
                "partial_failure": True,
                "success_rate": success_rate,
                "total_expected": total_expected,
                "total_received": len(results)
            }
        
        else:
            return {
                "success": True,
                "data": results,
                "success_rate": 1.0
            }

    def get_api_health_status(self) -> Dict[str, Any]:
        """
        Get current API health status and metrics
        
        Returns:
            Dict with health metrics and status
        """
        total_requests = self.api_metrics["total_requests"]
        success_rate = (
            self.api_metrics["successful_requests"] / total_requests 
            if total_requests > 0 else 1.0
        )
        
        # Determine health status
        if self.circuit_breaker.state == CircuitBreakerState.OPEN:
            status = "unhealthy"
        elif success_rate < 0.5:
            status = "degraded"
        elif success_rate < 0.9:
            status = "warning"
        else:
            status = "healthy"
        
        return {
            "status": status,
            "circuit_breaker_state": self.circuit_breaker.state.value,
            "success_rate": success_rate,
            "metrics": self.api_metrics.copy(),
            "timestamp": datetime.now(timezone.utc).isoformat()
        }

    def search_protein_interactions(
        self, 
        proteins: List[str], 
        species: int = DEFAULT_SPECIES, 
        limit: int = 10
    ) -> Dict[str, Any]:
        """
        Search for protein-protein interactions using STRING database

        Args:
            proteins: List of protein identifiers (gene names, UniProt IDs, etc.)
            species: NCBI taxonomy identifier (default: 9606 for Homo sapiens)
            limit: Maximum number of interactions to return

        Returns:
            Dict containing interaction data and metadata
        """
        with LogContext(
            operation="search_protein_interactions",
            parameters={
                "proteins": proteins,
                "species": species,
                "limit": limit,
                "protein_count": len(proteins) if proteins else 0
            }
        ) as log_ctx:
            try:
                # Validate protein identifiers
                protein_validation = validate_protein_identifiers(proteins, "proteins")
                if not protein_validation["valid"]:
                    validation_error_code = protein_validation.get("error_code", ValidationError.INVALID_PROTEIN_FORMAT)
                    log_ctx.set_error_code(validation_error_code)
                    log_ctx.log_error(
                        f"Protein validation failed: {protein_validation['error']}",
                        validation_error=validation_error_code,
                        invalid_count=len(protein_validation.get("details", {}).get("invalid_identifiers", []))
                    )
                    return create_validation_error_response(
                        message=protein_validation["error"],
                        provided_value=proteins,
                        expected_format="List of protein identifiers (gene names, UniProt IDs, etc.)",
                        suggestions=protein_validation.get("details", {}).get("invalid_identifiers", [])[:3] if protein_validation.get("details") else None,
                        api_endpoint="search_protein_interactions",
                        query_parameters={"proteins": proteins, "species": species, "limit": limit},
                        error_code=validation_error_code
                    ).to_dict()
                
                cleaned_proteins = protein_validation["cleaned"]
                log_ctx.log_info(f"Validated {len(cleaned_proteins)} protein identifiers", cleaned_count=len(cleaned_proteins))
                
                # Validate species
                species_validation = validate_species(species)
                if not species_validation["valid"]:
                    log_ctx.set_error_code(ValidationError.INVALID_SPECIES)
                    log_ctx.log_error(f"Species validation failed: {species_validation['error']}", provided_species=species)
                    return create_validation_error_response(
                        message=species_validation["error"],
                        provided_value=species,
                        expected_format="Positive integer NCBI taxonomy ID",
                        suggestions=[f"Use {DEFAULT_SPECIES} for human proteins"] + [str(s) for s in list(SUPPORTED_SPECIES.keys())[:3]],
                        api_endpoint="search_protein_interactions",
                        query_parameters={"proteins": proteins, "species": species, "limit": limit},
                        error_code=ValidationError.INVALID_SPECIES
                    ).to_dict()
                
                validated_species = species_validation["species"]
                
                # Validate limit
                limit_validation = validate_limit(limit)
                if not limit_validation["valid"]:
                    log_ctx.set_error_code(ValidationError.INVALID_LIMIT)
                    log_ctx.log_error(f"Limit validation failed: {limit_validation['error']}", provided_limit=limit)
                    return create_validation_error_response(
                        message=limit_validation["error"],
                        provided_value=limit,
                        expected_format=f"Positive integer between 1 and {MAX_LIMIT}",
                        suggestions=[str(DEFAULT_LIMIT), str(MAX_LIMIT)],
                        api_endpoint="search_protein_interactions",
                        query_parameters={"proteins": proteins, "species": species, "limit": limit},
                        error_code=ValidationError.INVALID_LIMIT
                    ).to_dict()
                
                validated_limit = limit_validation["limit"]

                log_ctx.log_info(
                    "Starting protein interaction search",
                    cleaned_protein_count=len(cleaned_proteins),
                    validated_species=validated_species,
                    validated_limit=validated_limit,
                    species_name=SUPPORTED_SPECIES.get(validated_species, "Unknown")
                )

                # Use STRING's interaction_partners endpoint
                url = f"{self.base_url}/tsv/interaction_partners"
                
                # Prepare parameters for STRING API
                params = {
                    "identifiers": "\r".join(cleaned_proteins),  # STRING expects \r as separator
                    "species": validated_species,
                    "limit": validated_limit,
                    "caller_identity": "target-identification-platform"
                }

                log_ctx.log_info(
                    "Calling STRING API interaction_partners endpoint",
                    endpoint="interaction_partners",
                    identifier_string_length=len(params["identifiers"])
                )

                # Make the resilient API request
                response = self._make_resilient_request(url, params, method="POST", log_context=log_ctx)
                
                # Parse TSV response
                lines = response.text.strip().split('\n')
                if not lines or len(lines) < 2:  # Need header + at least one data line
                    return {
                        "success": True,
                        "data": {
                            "interactions": [],
                            "query_proteins": cleaned_proteins,
                            "total_interactions": 0
                        },
                        "metadata": {
                            "species": species,
                            "limit": limit,
                            "api_endpoint": "interaction_partners",
                            "timestamp": datetime.now(timezone.utc).isoformat()
                        }
                    }

                # Parse header and data
                header = lines[0].split('\t')
                interactions = []

                for line in lines[1:]:
                    if line.strip():
                        fields = line.split('\t')
                        if len(fields) >= len(header):
                            row_data = dict(zip(header, fields))
                        
                        # Extract interaction information
                        string_id_a = row_data.get('stringId_A', '')
                        string_id_b = row_data.get('stringId_B', '')
                        preferred_name_a = row_data.get('preferredName_A', '')
                        preferred_name_b = row_data.get('preferredName_B', '')
                        
                        # Parse confidence score
                        score = row_data.get('score', '0')
                        try:
                            confidence_score = float(score) / 1000.0  # STRING scores are 0-1000, normalize to 0-1
                        except (ValueError, TypeError):
                            confidence_score = 0.0

                        # Parse evidence types from individual channels
                        evidence_types = []
                        evidence_scores = {}
                        
                        # STRING evidence channels
                        evidence_channels = {
                            'neighborhood': row_data.get('neighborhood', '0'),
                            'fusion': row_data.get('fusion', '0'),
                            'cooccurence': row_data.get('cooccurence', '0'),
                            'coexpression': row_data.get('coexpression', '0'),
                            'experimental': row_data.get('experimental', '0'),
                            'database': row_data.get('database', '0'),
                            'textmining': row_data.get('textmining', '0'),
                            'combined_score': row_data.get('combined_score', '0')
                        }
                        
                        for channel, score_str in evidence_channels.items():
                            try:
                                channel_score = float(score_str) / 1000.0
                                evidence_scores[channel] = channel_score
                                if channel_score > 0.15:  # Threshold for meaningful evidence
                                    evidence_types.append(channel)
                            except (ValueError, TypeError):
                                evidence_scores[channel] = 0.0

                        interaction = {
                            "protein_a": {
                                "string_id": string_id_a,
                                "preferred_name": preferred_name_a,
                                "species": validated_species
                            },
                            "protein_b": {
                                "string_id": string_id_b,
                                "preferred_name": preferred_name_b,
                                "species": validated_species
                            },
                            "confidence_score": confidence_score,
                            "evidence_types": evidence_types,
                            "evidence_scores": evidence_scores,
                            "interaction_type": "protein_protein_interaction"
                        }
                        
                        interactions.append(interaction)

                # Filter by confidence score if needed (keep interactions with score > 0.4)
                high_confidence_interactions = [
                    interaction for interaction in interactions 
                    if interaction["confidence_score"] > 0.4
                ]

                # Group interactions by query protein
                query_protein_interactions = {}
                for interaction in interactions:
                    protein_a_name = interaction["protein_a"]["preferred_name"]
                    protein_b_name = interaction["protein_b"]["preferred_name"]
                    
                    # Check which protein was in the original query
                    for query_protein in cleaned_proteins:
                        if (query_protein.upper() == protein_a_name.upper() or 
                            query_protein.upper() == protein_b_name.upper()):
                            if query_protein not in query_protein_interactions:
                                query_protein_interactions[query_protein] = []
                            query_protein_interactions[query_protein].append(interaction)

                # Log successful completion with metrics
                log_ctx.log_info(
                    "Successfully retrieved protein interactions",
                    total_interactions=len(interactions),
                    high_confidence_count=len(high_confidence_interactions),
                    query_proteins_with_interactions=len([p for p in query_protein_interactions if query_protein_interactions[p]]),
                    average_confidence=sum(i["confidence_score"] for i in interactions) / len(interactions) if interactions else 0
                )

                return {
                    "success": True,
                    "data": {
                        "interactions": interactions,
                        "proteins": cleaned_proteins,  # Add proteins field for test compatibility
                        "summary": {  # Add summary field for test compatibility
                            "total_interactions": len(interactions),
                            "high_confidence_interactions": len(high_confidence_interactions),
                            "query_proteins": len(cleaned_proteins)
                        },
                        "high_confidence_interactions": high_confidence_interactions,
                        "query_protein_interactions": query_protein_interactions,
                        "query_proteins": cleaned_proteins,
                        "total_interactions": len(interactions),
                        "high_confidence_count": len(high_confidence_interactions)
                    },
                    "metadata": {
                        "species": validated_species,
                        "limit": validated_limit,
                        "confidence_threshold": 0.4,
                        "api_endpoint": "interaction_partners",
                        "timestamp": datetime.now(timezone.utc).isoformat(),
                        "evidence_channels": list(evidence_channels.keys()),
                        "validation_warnings": self._collect_validation_warnings([protein_validation, species_validation, limit_validation])
                    }
                }

            except requests.exceptions.Timeout as e:
                # Handle timeout specifically
                error_code = APIError.TIMEOUT
                log_ctx.set_error_code(error_code)
                log_ctx.log_error(
                    f"STRING API request timed out: {str(e)}",
                    exception_type=type(e).__name__
                )
                
                return create_api_error_response(
                    message=f"STRING API request timed out: {str(e)}",
                    api_endpoint="search_protein_interactions",
                    query_parameters={"proteins": proteins, "species": species, "limit": limit},
                    error_code=error_code
                ).to_dict()
            except requests.exceptions.RequestException as e:
                # Determine specific error type
                error_code = APIError.CONNECTION_ERROR
                if hasattr(e, 'response') and e.response is not None:
                    if e.response.status_code == 429:
                        error_code = APIError.RATE_LIMITED
                    elif e.response.status_code >= 500:
                        error_code = APIError.SERVER_ERROR
                    elif e.response.status_code == 503:
                        error_code = APIError.SERVICE_UNAVAILABLE
                
                log_ctx.set_error_code(error_code)
                log_ctx.log_error(
                    f"STRING API request failed: {str(e)}",
                    exception_type=type(e).__name__,
                    status_code=getattr(e.response, 'status_code', None) if hasattr(e, 'response') else None,
                    response_text=getattr(e.response, 'text', None) if hasattr(e, 'response') else None
                )
                
                return create_api_error_response(
                    message=f"STRING API request failed: {str(e)}",
                    api_endpoint="search_protein_interactions",
                    status_code=getattr(e.response, 'status_code', None) if hasattr(e, 'response') else None,
                    response_text=getattr(e.response, 'text', None) if hasattr(e, 'response') else None,
                    query_parameters={"proteins": proteins, "species": species, "limit": limit},
                    error_code=error_code
                ).to_dict()
            except Exception as e:
                log_ctx.set_error_code("INTERNAL_ERROR")
                log_ctx.log_error(
                    f"Protein interaction search failed: {str(e)}",
                    exception_type=type(e).__name__
                )
                return create_standardized_response(
                    success=False,
                    error_code="INTERNAL_ERROR",
                    error_message=f"Protein interaction search failed: {str(e)}",
                    api_endpoint="search_protein_interactions",
                    query_parameters={"proteins": proteins, "species": species, "limit": limit}
                ).to_dict()

    def _collect_validation_warnings(self, validation_results: List[Dict[str, Any]]) -> List[str]:
        """
        Collect warnings from validation results
        
        Args:
            validation_results: List of validation result dictionaries
            
        Returns:
            List of warning messages
        """
        warnings = []
        for result in validation_results:
            if result.get("warning"):
                warnings.append(result["warning"])
            if result.get("warnings"):
                warnings.extend(result["warnings"])
        return warnings

    def get_functional_enrichment(
        self, 
        proteins: List[str], 
        species: int = DEFAULT_SPECIES
    ) -> Dict[str, Any]:
        """
        Perform functional enrichment analysis for a set of proteins

        Args:
            proteins: List of protein identifiers
            species: NCBI taxonomy identifier (default: 9606 for Homo sapiens)

        Returns:
            Dict containing enrichment results (GO terms, KEGG pathways, etc.)
        """
        with LogContext(
            operation="get_functional_enrichment",
            parameters={
                "proteins": proteins,
                "species": species,
                "protein_count": len(proteins) if proteins else 0
            }
        ) as log_ctx:
            try:
                # Validate protein identifiers (with minimum requirement for enrichment)
                protein_validation = validate_enrichment_proteins(proteins)
                if not protein_validation["valid"]:
                    return create_validation_error_response(
                        message=protein_validation["error"],
                        provided_value=proteins,
                        expected_format=f"List of at least {MIN_PROTEINS_FOR_ENRICHMENT} protein identifiers",
                        suggestions=[f"Provide at least {MIN_PROTEINS_FOR_ENRICHMENT} valid protein identifiers"],
                        api_endpoint="get_functional_enrichment",
                        query_parameters={"proteins": proteins, "species": species},
                        error_code=ValidationError.TOO_FEW_PROTEINS
                    ).to_dict()
                
                cleaned_proteins = protein_validation["cleaned"]
                
                # Validate species
                species_validation = validate_species(species)
                if not species_validation["valid"]:
                    return create_validation_error_response(
                        message=species_validation["error"],
                        provided_value=species,
                        expected_format="Positive integer NCBI taxonomy ID",
                        suggestions=[f"Use {DEFAULT_SPECIES} for human proteins"] + [str(s) for s in list(SUPPORTED_SPECIES.keys())[:3]],
                        api_endpoint="get_functional_enrichment",
                        query_parameters={"proteins": proteins, "species": species},
                        error_code=ValidationError.INVALID_SPECIES
                    ).to_dict()
                
                validated_species = species_validation["species"]

                log_ctx.log_info(f"Performing functional enrichment for {len(cleaned_proteins)} proteins, species {validated_species}")

                # Use STRING's enrichment endpoint
                url = f"{self.base_url}/tsv/enrichment"
                
                # Prepare parameters for STRING API
                params = {
                    "identifiers": "\r".join(cleaned_proteins),  # STRING expects \r as separator
                    "species": validated_species,
                    "caller_identity": "target-identification-platform"
                }

                # Make the resilient API request
                response = self._make_resilient_request(url, params, method="POST")
                
                # Parse TSV response
                lines = response.text.strip().split('\n')
                if not lines or len(lines) < 2:  # Need header + at least one data line
                    return {
                        "success": True,
                        "data": {
                            "enrichment_results": [],
                            "query_proteins": cleaned_proteins,
                            "total_terms": 0,
                            "significant_terms": 0
                        },
                        "metadata": {
                            "species": species,
                            "api_endpoint": "enrichment",
                            "timestamp": datetime.now(timezone.utc).isoformat(),
                            "significance_threshold": 0.05
                        }
                    }

                # Parse header and data
                header = lines[0].split('\t')
                enrichment_results = []

                for line in lines[1:]:
                    if line.strip():
                        fields = line.split('\t')
                        if len(fields) >= len(header):
                            row_data = dict(zip(header, fields))
                        
                            # Extract enrichment information
                            category = row_data.get('category', '')
                            term_id = row_data.get('term', '')
                            description = row_data.get('description', '')
                            
                            # Parse statistical values
                            try:
                                number_of_genes = int(row_data.get('number_of_genes', '0'))
                                number_of_genes_in_background = int(row_data.get('number_of_genes_in_background', '0'))
                                ncbiTaxonId = int(row_data.get('ncbiTaxonId', species))
                                inputGenes = row_data.get('inputGenes', '').split(',') if row_data.get('inputGenes') else []
                                preferredNames = row_data.get('preferredNames', '').split(',') if row_data.get('preferredNames') else []
                                
                                # Parse p-value and FDR
                                p_value_str = row_data.get('p_value', '1.0')
                                fdr_str = row_data.get('fdr', '1.0')
                                
                                try:
                                    p_value = float(p_value_str)
                                except (ValueError, TypeError):
                                    p_value = 1.0
                                    
                                try:
                                    fdr = float(fdr_str)
                                except (ValueError, TypeError):
                                    fdr = 1.0
                                    
                            except (ValueError, TypeError) as e:
                                logger.warning(f"Error parsing enrichment data: {str(e)}")
                                continue

                            # Classify enrichment category
                            enrichment_type = self._classify_enrichment_category(category)

                            enrichment_result = {
                                "term_id": term_id,
                                "term_name": description,
                                "category": category,
                                "enrichment_type": enrichment_type,
                                "p_value": p_value,
                                "fdr": fdr,
                                "number_of_genes": number_of_genes,
                                "number_of_genes_in_background": number_of_genes_in_background,
                                "input_genes": inputGenes,
                                "preferred_names": preferredNames,
                                "species": ncbiTaxonId,
                                "is_significant": fdr < 0.05  # Standard FDR threshold
                            }
                            
                            enrichment_results.append(enrichment_result)

                # Sort by significance (FDR)
                enrichment_results.sort(key=lambda x: x["fdr"])

                # Group results by enrichment type
                results_by_type = {}
                for result in enrichment_results:
                    enrichment_type = result["enrichment_type"]
                    if enrichment_type not in results_by_type:
                        results_by_type[enrichment_type] = []
                    results_by_type[enrichment_type].append(result)

                # Filter significant results
                significant_results = [
                    result for result in enrichment_results 
                    if result["is_significant"]
                ]

                # Get top results for each category
                top_results_by_type = {}
                for enrichment_type, results in results_by_type.items():
                    top_results_by_type[enrichment_type] = results[:10]  # Top 10 per category

                return {
                    "success": True,
                    "data": {
                        "enrichment_results": results_by_type,  # Change to dict format for test compatibility
                        "summary": {  # Add summary field for test compatibility
                            "total_terms": len(enrichment_results),
                            "significant_terms": len(significant_results),
                            "query_proteins": len(cleaned_proteins)
                        },
                        "significant_results": significant_results,
                        "results_by_type": results_by_type,
                        "top_results_by_type": top_results_by_type,
                        "query_proteins": cleaned_proteins,
                        "total_terms": len(enrichment_results),
                        "significant_terms": len(significant_results)
                    },
                    "metadata": {
                        "species": validated_species,
                        "api_endpoint": "enrichment",
                        "timestamp": datetime.now(timezone.utc).isoformat(),
                        "significance_threshold": 0.05,
                        "enrichment_types": list(results_by_type.keys()),
                        "validation_warnings": self._collect_validation_warnings([protein_validation, species_validation])
                    }
                }

            except requests.exceptions.Timeout as e:
                logger.error(f"STRING API request timed out: {str(e)}")
                return create_api_error_response(
                    message=f"STRING API request timed out: {str(e)}",
                    api_endpoint="get_functional_enrichment",
                    query_parameters={"proteins": proteins, "species": species},
                    error_code=APIError.TIMEOUT
                ).to_dict()
            except requests.exceptions.RequestException as e:
                # Determine specific error type
                error_code = APIError.CONNECTION_ERROR
                if hasattr(e, 'response') and e.response is not None:
                    if e.response.status_code == 429:
                        error_code = APIError.RATE_LIMITED
                    elif e.response.status_code >= 500:
                        error_code = APIError.SERVER_ERROR
                    elif e.response.status_code == 503:
                        error_code = APIError.SERVICE_UNAVAILABLE
                
                logger.error(f"STRING API request failed: {str(e)}")
                return create_api_error_response(
                    message=f"STRING API request failed: {str(e)}",
                    api_endpoint="get_functional_enrichment",
                    status_code=getattr(e.response, 'status_code', None) if hasattr(e, 'response') else None,
                    response_text=getattr(e.response, 'text', None) if hasattr(e, 'response') else None,
                    query_parameters={"proteins": proteins, "species": species},
                    error_code=error_code
                ).to_dict()
            except Exception as e:
                logger.error(f"STRING functional enrichment failed: {str(e)}")
                return create_standardized_response(
                    success=False,
                    error_code="INTERNAL_ERROR",
                    error_message=f"Functional enrichment failed: {str(e)}",
                    api_endpoint="get_functional_enrichment",
                    query_parameters={"proteins": proteins, "species": species}
                ).to_dict()

    def get_network_data(
        self, 
        proteins: List[str], 
        species: int = DEFAULT_SPECIES, 
        network_type: str = "functional"
    ) -> Dict[str, Any]:
        """
        Retrieve network topology and interaction data

        Args:
            proteins: List of protein identifiers
            species: NCBI taxonomy identifier (default: 9606 for Homo sapiens)
            network_type: Type of network (functional, physical, etc.)

        Returns:
            Dict containing network nodes, edges, and topology information
        """
        try:
            # Validate protein identifiers
            protein_validation = validate_protein_identifiers(proteins, "proteins")
            if not protein_validation["valid"]:
                validation_error_code = protein_validation.get("error_code", ValidationError.INVALID_PROTEIN_FORMAT)
                return create_validation_error_response(
                    message=protein_validation["error"],
                    provided_value=proteins,
                    expected_format="List of protein identifiers (gene names, UniProt IDs, etc.)",
                    suggestions=protein_validation.get("details", {}).get("invalid_identifiers", [])[:3] if protein_validation.get("details") else None,
                    api_endpoint="get_network_data",
                    query_parameters={"proteins": proteins, "species": species, "network_type": network_type},
                    error_code=validation_error_code
                ).to_dict()
            
            cleaned_proteins = protein_validation["cleaned"]
            
            # Validate species
            species_validation = validate_species(species)
            if not species_validation["valid"]:
                return create_validation_error_response(
                    message=species_validation["error"],
                    provided_value=species,
                    expected_format="Positive integer NCBI taxonomy ID",
                    suggestions=[f"Use {DEFAULT_SPECIES} for human proteins"] + [str(s) for s in list(SUPPORTED_SPECIES.keys())[:3]],
                    api_endpoint="get_network_data",
                    query_parameters={"proteins": proteins, "species": species, "network_type": network_type},
                    error_code=ValidationError.INVALID_SPECIES
                ).to_dict()
            
            validated_species = species_validation["species"]
            
            # Validate network type
            network_validation = validate_network_type(network_type)
            if not network_validation["valid"]:
                return create_validation_error_response(
                    message=network_validation["error"],
                    provided_value=network_type,
                    expected_format="One of: functional, physical, all",
                    suggestions=network_validation.get("valid_types", ["functional", "physical", "all"]),
                    api_endpoint="get_network_data",
                    query_parameters={"proteins": proteins, "species": species, "network_type": network_type},
                    error_code=ValidationError.INVALID_NETWORK_TYPE
                ).to_dict()
            
            validated_network_type = network_validation["network_type"]

            logger.info(f"Retrieving network data for {len(cleaned_proteins)} proteins, species {validated_species}, network_type {validated_network_type}")

            # Use STRING's network endpoint to get both nodes and edges
            network_url = f"{self.base_url}/tsv/network"
            
            # Prepare parameters for STRING API
            params = {
                "identifiers": "\r".join(cleaned_proteins),  # STRING expects \r as separator
                "species": validated_species,
                "caller_identity": "target-identification-platform"
            }

            # Make the resilient API request for network data
            response = self._make_resilient_request(network_url, params, method="POST")
            
            # Parse TSV response for network edges
            lines = response.text.strip().split('\n')
            edges = []
            nodes_set = set()

            if lines and len(lines) >= 2:  # Need header + at least one data line
                # Parse header and data
                header = lines[0].split('\t')

                for line in lines[1:]:
                    if line.strip():
                        fields = line.split('\t')
                        if len(fields) >= len(header):
                            row_data = dict(zip(header, fields))
                            
                            # Extract edge information
                            string_id_a = row_data.get('stringId_A', '')
                            string_id_b = row_data.get('stringId_B', '')
                            preferred_name_a = row_data.get('preferredName_A', '')
                            preferred_name_b = row_data.get('preferredName_B', '')
                            
                            # Parse confidence score
                            score = row_data.get('score', '0')
                            try:
                                confidence_score = float(score) / 1000.0  # STRING scores are 0-1000, normalize to 0-1
                            except (ValueError, TypeError):
                                confidence_score = 0.0

                            # Add nodes to set
                            nodes_set.add((string_id_a, preferred_name_a))
                            nodes_set.add((string_id_b, preferred_name_b))

                            # Create edge
                            edge = {
                                "source": preferred_name_a,
                                "target": preferred_name_b,
                                "protein_a": preferred_name_a,  # Add protein_a field for test compatibility
                                "protein_b": preferred_name_b,  # Add protein_b field for test compatibility
                                "source_string_id": string_id_a,
                                "target_string_id": string_id_b,
                                "confidence": confidence_score,
                                "score": confidence_score,  # Add score field for test compatibility
                                "weight": confidence_score,  # Use confidence as edge weight
                                "interaction_type": "protein_protein_interaction"
                            }
                            
                            edges.append(edge)

            # Get additional node information using the resolve endpoint
            nodes = []
            if nodes_set:
                # Extract unique protein names for node annotation
                unique_proteins = list(set([name for _, name in nodes_set if name]))
                
                # Get protein annotations for nodes
                annotations_result = self.resolve_protein_identifiers(unique_proteins, validated_species)
                
                # Create a mapping of protein names to annotations
                protein_annotations = {}
                if annotations_result.get("success") and annotations_result.get("data"):
                    for resolved in annotations_result["data"].get("resolved_identifiers", []):
                        preferred_name = resolved.get("preferred_name", "")
                        if preferred_name:
                            protein_annotations[preferred_name] = {
                                "string_id": resolved.get("string_id", ""),
                                "annotation": resolved.get("annotation", ""),
                                "identifier_type": resolved.get("identifier_type", "")
                            }

                # Create nodes with annotations
                for string_id, preferred_name in nodes_set:
                    if preferred_name:  # Only add nodes with valid names
                        node = {
                            "id": preferred_name,
                            "name": preferred_name,
                            "preferred_name": preferred_name,  # Add preferred_name field for test compatibility
                            "string_id": string_id,
                            "species": validated_species,
                            "degree": 0,  # Will be calculated below
                            "is_query_protein": preferred_name.upper() in [p.upper() for p in cleaned_proteins]
                        }
                        
                        # Add annotation if available
                        if preferred_name in protein_annotations:
                            node.update(protein_annotations[preferred_name])
                        
                        nodes.append(node)

            # Calculate node degrees (number of connections)
            node_degrees = {}
            for edge in edges:
                source = edge["source"]
                target = edge["target"]
                node_degrees[source] = node_degrees.get(source, 0) + 1
                node_degrees[target] = node_degrees.get(target, 0) + 1

            # Update node degrees
            for node in nodes:
                node["degree"] = node_degrees.get(node["id"], 0)

            # Filter edges by confidence if needed
            high_confidence_edges = [
                edge for edge in edges 
                if edge["confidence"] > 0.4
            ]

            # Calculate network statistics
            network_stats = {
                "total_nodes": len(nodes),
                "total_edges": len(edges),
                "high_confidence_edges": len(high_confidence_edges),
                "query_proteins_in_network": len([n for n in nodes if n["is_query_protein"]]),
                "average_degree": sum(node_degrees.values()) / len(node_degrees) if node_degrees else 0,
                "max_degree": max(node_degrees.values()) if node_degrees else 0,
                "network_density": (2 * len(edges)) / (len(nodes) * (len(nodes) - 1)) if len(nodes) > 1 else 0
            }

            # Group nodes by query vs non-query
            query_nodes = [node for node in nodes if node["is_query_protein"]]
            neighbor_nodes = [node for node in nodes if not node["is_query_protein"]]

            return {
                "success": True,
                "data": {
                    "nodes": nodes,  # Add nodes field for test compatibility
                    "edges": edges,  # Add edges field for test compatibility
                    "network_stats": network_stats,  # Add network_stats field for test compatibility
                    "network": {
                        "nodes": nodes,
                        "edges": edges,
                        "high_confidence_edges": high_confidence_edges
                    },
                    "query_nodes": query_nodes,
                    "neighbor_nodes": neighbor_nodes,
                    "network_statistics": network_stats,
                    "query_proteins": cleaned_proteins,
                    "network_type": validated_network_type
                },
                "metadata": {
                    "species": validated_species,
                    "network_type": validated_network_type,
                    "confidence_threshold": 0.4,
                    "api_endpoint": "network",
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "max_proteins_limit": MAX_PROTEINS_PER_REQUEST,
                    "validation_warnings": self._collect_validation_warnings([protein_validation, species_validation, network_validation])
                }
            }

        except requests.exceptions.Timeout as e:
            logger.error(f"STRING API request timed out: {str(e)}")
            return create_api_error_response(
                message=f"STRING API request timed out: {str(e)}",
                api_endpoint="get_network_data",
                query_parameters={"proteins": proteins, "species": species, "network_type": network_type},
                error_code=APIError.TIMEOUT
            ).to_dict()
        except requests.exceptions.RequestException as e:
            # Determine specific error type
            error_code = APIError.CONNECTION_ERROR
            if hasattr(e, 'response') and e.response is not None:
                if e.response.status_code == 429:
                    error_code = APIError.RATE_LIMITED
                elif e.response.status_code >= 500:
                    error_code = APIError.SERVER_ERROR
                elif e.response.status_code == 503:
                    error_code = APIError.SERVICE_UNAVAILABLE
            
            logger.error(f"STRING API request failed: {str(e)}")
            return create_api_error_response(
                message=f"STRING API request failed: {str(e)}",
                api_endpoint="get_network_data",
                status_code=getattr(e.response, 'status_code', None) if hasattr(e, 'response') else None,
                response_text=getattr(e.response, 'text', None) if hasattr(e, 'response') else None,
                query_parameters={"proteins": proteins, "species": species, "network_type": network_type},
                error_code=error_code
            ).to_dict()
        except Exception as e:
            logger.error(f"STRING network data retrieval failed: {str(e)}")
            return create_standardized_response(
                success=False,
                error_code="INTERNAL_ERROR",
                error_message=f"Network data retrieval failed: {str(e)}",
                api_endpoint="get_network_data",
                query_parameters={"proteins": proteins, "species": species, "network_type": network_type}
            ).to_dict()

    def get_protein_annotations(
        self, 
        proteins: List[str], 
        species: int = DEFAULT_SPECIES
    ) -> Dict[str, Any]:
        """
        Get protein functional annotations and descriptions

        Args:
            proteins: List of protein identifiers
            species: NCBI taxonomy identifier (default: 9606 for Homo sapiens)

        Returns:
            Dict containing protein annotations, descriptions, and functional information
        """
        try:
            # Validate protein identifiers
            protein_validation = validate_protein_identifiers(proteins, "proteins")
            if not protein_validation["valid"]:
                validation_error_code = protein_validation.get("error_code", ValidationError.INVALID_PROTEIN_FORMAT)
                return create_validation_error_response(
                    message=protein_validation["error"],
                    provided_value=proteins,
                    expected_format="List of protein identifiers (gene names, UniProt IDs, etc.)",
                    suggestions=protein_validation.get("details", {}).get("invalid_identifiers", [])[:3] if protein_validation.get("details") else None,
                    api_endpoint="get_protein_annotations",
                    query_parameters={"proteins": proteins, "species": species},
                    error_code=validation_error_code
                ).to_dict()
            
            cleaned_proteins = protein_validation["cleaned"]
            
            # Validate species
            species_validation = validate_species(species)
            if not species_validation["valid"]:
                return create_validation_error_response(
                    message=species_validation["error"],
                    provided_value=species,
                    expected_format="Positive integer NCBI taxonomy ID",
                    suggestions=[f"Use {DEFAULT_SPECIES} for human proteins"] + [str(s) for s in list(SUPPORTED_SPECIES.keys())[:3]],
                    api_endpoint="get_protein_annotations",
                    query_parameters={"proteins": proteins, "species": species}
                ).to_dict()
            
            validated_species = species_validation["species"]

            logger.info(f"Retrieving annotations for {len(cleaned_proteins)} proteins, species {validated_species}")

            # First, resolve protein identifiers to get basic information
            resolve_result = self.resolve_protein_identifiers(cleaned_proteins, validated_species)
            
            if not resolve_result.get("success"):
                return {
                    "success": False,
                    "error": f"Failed to resolve protein identifiers: {resolve_result.get('error', 'Unknown error')}",
                    "proteins": cleaned_proteins,
                    "species": species
                }

            resolved_data = resolve_result.get("data", {})
            resolved_identifiers = resolved_data.get("resolved_identifiers", [])
            unresolved_identifiers = resolved_data.get("unresolved_identifiers", [])

            # Process resolved proteins to create detailed annotations
            annotations = []
            
            for resolved in resolved_identifiers:
                string_id = resolved.get("string_id", "")
                preferred_name = resolved.get("preferred_name", "")
                annotation_text = resolved.get("annotation", "")
                input_identifier = resolved.get("input_identifier", "")
                identifier_type = resolved.get("identifier_type", "")

                # Parse the annotation text to extract structured information
                parsed_annotation = self._parse_protein_annotation(annotation_text)

                # Create comprehensive annotation object
                protein_annotation = {
                    "input_identifier": input_identifier,
                    "preferred_name": preferred_name,
                    "string_id": string_id,
                    "species": validated_species,
                    "identifier_type": identifier_type,
                    "description": parsed_annotation.get("description", ""),
                    "annotation": annotation_text,  # Add annotation field for test compatibility
                    "full_annotation": annotation_text,
                    "functional_domains": parsed_annotation.get("domains", []),
                    "subcellular_localization": parsed_annotation.get("localization", []),
                    "biological_processes": parsed_annotation.get("processes", []),
                    "molecular_functions": parsed_annotation.get("functions", []),
                    "protein_families": parsed_annotation.get("families", []),
                    "keywords": parsed_annotation.get("keywords", [])
                }

                annotations.append(protein_annotation)

            # Try to get additional functional information using enrichment data
            # This provides GO terms and pathway information
            enrichment_result = None
            if len(cleaned_proteins) >= 2:  # Enrichment requires at least 2 proteins
                enrichment_result = self.get_functional_enrichment(cleaned_proteins, validated_species)

            # Extract relevant functional categories for each protein
            functional_categories = {}
            if enrichment_result and enrichment_result.get("success"):
                enrichment_data = enrichment_result.get("data", {})
                results_by_type = enrichment_data.get("results_by_type", {})
                
                # Extract GO terms and pathways that might be relevant to individual proteins
                for category_type, results in results_by_type.items():
                    if category_type in ["GO_Biological_Process", "GO_Molecular_Function", "GO_Cellular_Component", "KEGG_Pathways"]:
                        for result in results[:5]:  # Top 5 results per category
                            term_proteins = result.get("preferred_names", [])
                            for protein_name in term_proteins:
                                if protein_name not in functional_categories:
                                    functional_categories[protein_name] = {
                                        "go_terms": [],
                                        "pathways": [],
                                        "processes": []
                                    }
                                
                                if category_type.startswith("GO_"):
                                    functional_categories[protein_name]["go_terms"].append({
                                        "term_id": result.get("term_id", ""),
                                        "term_name": result.get("term_name", ""),
                                        "category": category_type,
                                        "p_value": result.get("p_value", 1.0),
                                        "fdr": result.get("fdr", 1.0)
                                    })
                                elif category_type == "KEGG_Pathways":
                                    functional_categories[protein_name]["pathways"].append({
                                        "pathway_id": result.get("term_id", ""),
                                        "pathway_name": result.get("term_name", ""),
                                        "p_value": result.get("p_value", 1.0),
                                        "fdr": result.get("fdr", 1.0)
                                    })

            # Enhance annotations with functional categories
            for annotation in annotations:
                protein_name = annotation["preferred_name"]
                if protein_name in functional_categories:
                    annotation.update(functional_categories[protein_name])
                else:
                    annotation.update({
                        "go_terms": [],
                        "pathways": [],
                        "processes": []
                    })

            # Group annotations by input identifier for easy lookup
            annotations_by_input = {}
            for annotation in annotations:
                input_id = annotation["input_identifier"]
                if input_id not in annotations_by_input:
                    annotations_by_input[input_id] = []
                annotations_by_input[input_id].append(annotation)

            return {
                "success": True,
                "data": {
                    "annotations": annotations,
                    "summary": {  # Add summary field for test compatibility
                        "total_annotations": len(annotations),
                        "resolution_rate": len(annotations) / len(cleaned_proteins) if cleaned_proteins else 0,
                        "query_proteins": len(cleaned_proteins)
                    },
                    "annotations_by_input": annotations_by_input,
                    "resolved_proteins": [ann["preferred_name"] for ann in annotations],
                    "unresolved_proteins": unresolved_identifiers,
                    "query_proteins": cleaned_proteins,
                    "total_annotations": len(annotations),
                    "resolution_rate": len(annotations) / len(cleaned_proteins) if cleaned_proteins else 0
                },
                "metadata": {
                    "species": validated_species,
                    "api_endpoint": "annotations",
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "includes_enrichment_data": enrichment_result is not None and enrichment_result.get("success", False),
                    "validation_warnings": self._collect_validation_warnings([protein_validation, species_validation])
                }
            }

        except Exception as e:
            logger.error(f"STRING protein annotation retrieval failed: {str(e)}")
            return create_standardized_response(
                success=False,
                error_code="INTERNAL_ERROR",
                error_message=f"Protein annotation retrieval failed: {str(e)}",
                api_endpoint="get_protein_annotations",
                query_parameters={"proteins": proteins, "species": species}
            ).to_dict()

    def _parse_protein_annotation(self, annotation_text: str) -> Dict[str, Any]:
        """
        Parse protein annotation text to extract structured information
        
        Args:
            annotation_text: Raw annotation text from STRING
            
        Returns:
            Dict containing parsed annotation components
        """
        if not annotation_text:
            return {
                "description": "",
                "domains": [],
                "localization": [],
                "processes": [],
                "functions": [],
                "families": [],
                "keywords": []
            }

        # Extract the main description (usually the first sentence)
        sentences = annotation_text.split('. ')
        description = sentences[0] if sentences else annotation_text[:200]

        # Look for common annotation patterns
        domains = []
        localization = []
        processes = []
        functions = []
        families = []
        keywords = []

        text_lower = annotation_text.lower()

        # Extract domain information
        domain_patterns = [
            "domain", "motif", "region", "zinc finger", "helix", "beta sheet",
            "kinase domain", "binding domain", "catalytic domain"
        ]
        for pattern in domain_patterns:
            if pattern in text_lower:
                domains.append(pattern.title())

        # Extract subcellular localization
        localization_patterns = [
            "nucleus", "cytoplasm", "mitochondria", "membrane", "extracellular",
            "endoplasmic reticulum", "golgi", "lysosome", "peroxisome", "cytosol",
            "nuclear", "cytoplasmic", "mitochondrial", "membrane-bound"
        ]
        for pattern in localization_patterns:
            if pattern in text_lower:
                localization.append(pattern.title())

        # Extract biological processes
        process_patterns = [
            "cell cycle", "apoptosis", "transcription", "translation", "dna repair",
            "signal transduction", "metabolism", "proliferation", "differentiation",
            "development", "immune response", "stress response"
        ]
        for pattern in process_patterns:
            if pattern in text_lower:
                processes.append(pattern.title())

        # Extract molecular functions
        function_patterns = [
            "kinase", "phosphatase", "ligase", "transferase", "hydrolase",
            "oxidoreductase", "lyase", "isomerase", "binding", "catalytic",
            "enzyme", "receptor", "transporter", "channel"
        ]
        for pattern in function_patterns:
            if pattern in text_lower:
                functions.append(pattern.title())

        # Extract protein families
        family_patterns = [
            "family", "superfamily", "group", "class", "type", "subfamily"
        ]
        for pattern in family_patterns:
            if pattern in text_lower:
                # Try to extract the actual family name
                words = annotation_text.split()
                for i, word in enumerate(words):
                    if pattern in word.lower() and i > 0:
                        family_name = words[i-1] + " " + word
                        families.append(family_name.title())

        # Extract general keywords
        keyword_patterns = [
            "tumor suppressor", "oncogene", "transcription factor", "growth factor",
            "hormone", "cytokine", "antibody", "antigen", "inhibitor", "activator"
        ]
        for pattern in keyword_patterns:
            if pattern in text_lower:
                keywords.append(pattern.title())

        return {
            "description": description,
            "domains": list(set(domains)),  # Remove duplicates
            "localization": list(set(localization)),
            "processes": list(set(processes)),
            "functions": list(set(functions)),
            "families": list(set(families)),
            "keywords": list(set(keywords))
        }

    def resolve_protein_identifiers(
        self, 
        identifiers: List[str], 
        species: int = DEFAULT_SPECIES
    ) -> Dict[str, Any]:
        """
        Map between different protein identifier types (gene names, UniProt IDs, Ensembl IDs)

        Args:
            identifiers: List of protein identifiers in various formats
            species: NCBI taxonomy identifier (default: 9606 for Homo sapiens)

        Returns:
            Dict containing identifier mappings and disambiguation information
        """
        try:
            # Validate protein identifiers
            identifier_validation = validate_protein_identifiers(identifiers, "identifiers")
            if not identifier_validation["valid"]:
                return create_validation_error_response(
                    message=identifier_validation["error"],
                    provided_value=identifiers,
                    expected_format="List of protein identifiers (gene names, UniProt IDs, Ensembl IDs, etc.)",
                    suggestions=identifier_validation.get("details", {}).get("invalid_identifiers", [])[:3] if identifier_validation.get("details") else None,
                    api_endpoint="resolve_protein_identifiers",
                    query_parameters={"identifiers": identifiers, "species": species}
                ).to_dict()
            
            cleaned_identifiers = identifier_validation["cleaned"]
            
            # Validate species
            species_validation = validate_species(species)
            if not species_validation["valid"]:
                return create_validation_error_response(
                    message=species_validation["error"],
                    provided_value=species,
                    expected_format="Positive integer NCBI taxonomy ID",
                    suggestions=[f"Use {DEFAULT_SPECIES} for human proteins"] + [str(s) for s in list(SUPPORTED_SPECIES.keys())[:3]],
                    api_endpoint="resolve_protein_identifiers",
                    query_parameters={"identifiers": identifiers, "species": species}
                ).to_dict()
            
            validated_species = species_validation["species"]

            logger.info(f"Resolving {len(cleaned_identifiers)} protein identifiers for species {validated_species}")

            # Use STRING's resolve endpoint to map identifiers
            url = f"{self.base_url}/tsv/resolve"
            
            # Prepare parameters for STRING API
            params = {
                "identifiers": "\r".join(cleaned_identifiers),  # STRING expects \r as separator
                "species": validated_species,
                "caller_identity": "target-identification-platform"
            }

            # Make the resilient API request
            response = self._make_resilient_request(url, params, method="POST")
            
            # Parse TSV response
            lines = response.text.strip().split('\n')
            if not lines or len(lines) < 2:  # Need header + at least one data line
                return {
                    "success": True,
                    "data": {
                        "resolved_identifiers": [],
                        "unresolved_identifiers": cleaned_identifiers,
                        "total_input": len(cleaned_identifiers),
                        "total_resolved": 0
                    },
                    "metadata": {
                        "species": species,
                        "api_endpoint": "resolve",
                        "timestamp": datetime.now(timezone.utc).isoformat()
                    }
                }

            # Parse header and data
            header = lines[0].split('\t')
            resolved_data = []
            resolved_input_ids = set()

            for line in lines[1:]:
                if line.strip():
                    fields = line.split('\t')
                    if len(fields) >= len(header):
                        row_data = dict(zip(header, fields))
                        
                        # Extract key information
                        input_identifier = row_data.get('queryItem', '')
                        string_id = row_data.get('stringId', '')
                        preferred_name = row_data.get('preferredName', '')
                        annotation = row_data.get('annotation', '')
                        
                        resolved_data.append({
                            "input_identifier": input_identifier,
                            "string_id": string_id,
                            "preferred_name": preferred_name,
                            "annotation": annotation,
                            "species": validated_species,
                            "identifier_type": self._classify_identifier_type(input_identifier)
                        })
                        
                        resolved_input_ids.add(input_identifier)

            # Identify unresolved identifiers
            unresolved_identifiers = [
                identifier for identifier in cleaned_identifiers 
                if identifier not in resolved_input_ids
            ]

            # Group by input identifier for disambiguation
            identifier_groups = {}
            for item in resolved_data:
                input_id = item["input_identifier"]
                if input_id not in identifier_groups:
                    identifier_groups[input_id] = []
                identifier_groups[input_id].append(item)

            # Check for ambiguous mappings
            ambiguous_mappings = {
                input_id: mappings for input_id, mappings in identifier_groups.items()
                if len(mappings) > 1
            }

            return {
                "success": True,
                "data": {
                    "resolved_proteins": resolved_data,  # Add resolved_proteins field for test compatibility
                    "resolution_summary": {  # Add resolution_summary field for test compatibility
                        "total_input": len(cleaned_identifiers),
                        "successfully_resolved": len(resolved_input_ids)
                    },
                    "resolved_identifiers": resolved_data,
                    "unresolved_identifiers": unresolved_identifiers,
                    "ambiguous_mappings": ambiguous_mappings,
                    "identifier_groups": identifier_groups,
                    "total_input": len(cleaned_identifiers),
                    "total_resolved": len(resolved_input_ids),
                    "resolution_rate": len(resolved_input_ids) / len(cleaned_identifiers) if cleaned_identifiers else 0
                },
                "metadata": {
                    "species": validated_species,
                    "api_endpoint": "resolve",
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "supported_formats": ["gene_name", "uniprot_id", "ensembl_id", "string_id"],
                    "validation_warnings": self._collect_validation_warnings([identifier_validation, species_validation])
                }
            }

        except requests.exceptions.Timeout as e:
            logger.error(f"STRING API request timed out: {str(e)}")
            return create_api_error_response(
                message=f"STRING API request timed out: {str(e)}",
                api_endpoint="resolve_protein_identifiers",
                query_parameters={"identifiers": identifiers, "species": species},
                error_code=APIError.TIMEOUT
            ).to_dict()
        except requests.exceptions.RequestException as e:
            # Determine specific error type
            error_code = APIError.CONNECTION_ERROR
            if hasattr(e, 'response') and e.response is not None:
                if e.response.status_code == 429:
                    error_code = APIError.RATE_LIMITED
                elif e.response.status_code >= 500:
                    error_code = APIError.SERVER_ERROR
                elif e.response.status_code == 503:
                    error_code = APIError.SERVICE_UNAVAILABLE
            
            logger.error(f"STRING API request failed: {str(e)}")
            return create_api_error_response(
                message=f"STRING API request failed: {str(e)}",
                api_endpoint="resolve_protein_identifiers",
                status_code=getattr(e.response, 'status_code', None) if hasattr(e, 'response') else None,
                response_text=getattr(e.response, 'text', None) if hasattr(e, 'response') else None,
                query_parameters={"identifiers": identifiers, "species": species},
                error_code=error_code
            ).to_dict()
        except Exception as e:
            logger.error(f"STRING protein identifier resolution failed: {str(e)}")
            return create_standardized_response(
                success=False,
                error_code="INTERNAL_ERROR",
                error_message=f"Protein identifier resolution failed: {str(e)}",
                api_endpoint="resolve_protein_identifiers",
                query_parameters={"identifiers": identifiers, "species": species}
            ).to_dict()

    def _classify_identifier_type(self, identifier: str) -> str:
        """
        Classify the type of protein identifier based on its format
        
        Args:
            identifier: The protein identifier to classify
            
        Returns:
            String indicating the likely identifier type
        """
        if not identifier:
            return "unknown"
            
        identifier = identifier.strip()
        
        # UniProt ID patterns (e.g., P04637, Q9Y6K9)
        if len(identifier) == 6 and identifier[0].isalpha() and identifier[1:].isalnum():
            return "uniprot_id"
        
        # Ensembl gene ID patterns (e.g., ENSG00000141510)
        if identifier.startswith("ENSG"):
            return "ensembl_gene_id"
            
        # Ensembl protein ID patterns (e.g., ENSP00000269305)
        if identifier.startswith("ENSP"):
            return "ensembl_protein_id"
            
        # STRING ID patterns (e.g., 9606.ENSP00000269305)
        if "." in identifier and identifier.split(".")[0].isdigit():
            return "string_id"
            
        # RefSeq patterns (e.g., NP_000537)
        if identifier.startswith(("NP_", "XP_", "YP_")):
            return "refseq_id"
            
        # Gene symbols are typically short, uppercase, and contain only letters/numbers
        if len(identifier) <= 20 and identifier.replace("_", "").replace("-", "").isalnum():
            return "gene_name"
            
        return "unknown"

    def _classify_enrichment_category(self, category: str) -> str:
        """
        Classify the enrichment category into broader types
        
        Args:
            category: The enrichment category from STRING
            
        Returns:
            String indicating the broader enrichment type
        """
        if not category:
            return "unknown"
            
        category_lower = category.lower()
        
        # Gene Ontology categories
        if "biological_process" in category_lower or "go_biological_process" in category_lower:
            return "GO_Biological_Process"
        elif "molecular_function" in category_lower or "go_molecular_function" in category_lower:
            return "GO_Molecular_Function"
        elif "cellular_component" in category_lower or "go_cellular_component" in category_lower:
            return "GO_Cellular_Component"
        elif category_lower.startswith("go:") or "gene_ontology" in category_lower:
            return "Gene_Ontology"
            
        # KEGG pathways
        elif "kegg" in category_lower or "pathway" in category_lower:
            return "KEGG_Pathways"
            
        # Reactome pathways
        elif "reactome" in category_lower:
            return "Reactome_Pathways"
            
        # UniProt keywords
        elif "uniprot" in category_lower or "keyword" in category_lower:
            return "UniProt_Keywords"
            
        # Pfam domains
        elif "pfam" in category_lower or "domain" in category_lower:
            return "Protein_Domains"
            
        # InterPro
        elif "interpro" in category_lower:
            return "InterPro"
            
        # SMART domains
        elif "smart" in category_lower:
            return "SMART_Domains"
            
        # Tissue expression
        elif "tissue" in category_lower or "expression" in category_lower:
            return "Tissue_Expression"
            
        # Disease associations
        elif "disease" in category_lower or "omim" in category_lower:
            return "Disease_Associations"
            
        return "Other"


# Initialize the tool
string_tool = StringProteinDBTool()


def handler(event, context):
    """
    AWS Lambda handler for Amazon Bedrock Agentcore Gateway tool invocations

    Agentcore Gateway sends only the tool parameters, not the tool name.
    We need to infer the tool from the parameter structure.
    """
    with LogContext(
        operation="lambda_handler",
        parameters={
            "event_keys": list(event.keys()) if event else [],
            "context_request_id": getattr(context, 'aws_request_id', None) if context else None,
            "function_name": getattr(context, 'function_name', None) if context else None
        }
    ) as log_ctx:
        try:
            log_ctx.log_info(
                "Lambda handler invoked",
                event_size=len(json.dumps(event, default=str)) if event else 0,
                event_keys=list(event.keys()) if event else []
            )

            # Check if tool_name is explicitly provided (for testing or direct calls)
            if "tool_name" in event:
                tool_name = event["tool_name"]
                parameters = event.get("parameters", {})
            else:
                # Agentcore Gateway sends only parameters, we need to infer the tool
                tool_name = infer_tool_from_parameters(event)
                parameters = event  # The entire event is the parameters

            log_ctx.log_info(
                "Tool inference completed",
                inferred_tool=tool_name,
                parameter_count=len(parameters) if parameters else 0
            )

            if not tool_name:
                error_msg = f"Could not infer tool from parameters: {list(event.keys())}"
                log_ctx.set_error_code("TOOL_INFERENCE_FAILED")
                log_ctx.log_error(error_msg, available_keys=list(event.keys()) if event else [])
                return create_error_response(error_msg, event)

            # Route to appropriate tool function
            result = route_tool_call(tool_name, parameters)

            # Check if the tool execution was successful
            result_size = len(json.dumps(result, default=str)) if result else 0
            log_ctx.set_response_size(result_size)
            
            is_success = result.get("success", False) if isinstance(result, dict) else False
            
            if is_success:
                log_ctx.log_info(
                    "Tool execution completed successfully",
                    tool_name=tool_name,
                    result_success=is_success,
                    result_size=result_size
                )
                # Return response in the format expected by Agentcore Gateway
                return create_success_response(result, event)
            else:
                log_ctx.log_error(
                    "Tool execution failed",
                    tool_name=tool_name,
                    result_success=is_success,
                    error_message=result.get("error", {}).get("message", "Unknown error") if isinstance(result, dict) else "Unknown error"
                )
                # Return error response with 500 status code for tool execution failures
                error_message = result.get("error", {}).get("message", "Tool execution failed") if isinstance(result, dict) else "Tool execution failed"
                error_details = result.get("error", {}) if isinstance(result, dict) else {}
                
                # Preserve original error code if it's a validation error, otherwise use TOOL_EXECUTION_ERROR
                original_error_code = error_details.get("code")
                validation_error_codes = [
                    "EMPTY_INPUT", "INVALID_PROTEIN_FORMAT", "INVALID_PARAMETER_TYPE", 
                    "INVALID_SPECIES", "TOO_MANY_PROTEINS", "TOO_FEW_PROTEINS",
                    "INVALID_LIMIT", "INVALID_NETWORK_TYPE"
                ]
                if original_error_code and original_error_code in validation_error_codes:
                    error_code = original_error_code
                    status_code = 400  # Validation errors should be 400, not 500
                else:
                    error_code = "TOOL_EXECUTION_ERROR"
                    status_code = 500
                
                # Create standardized error response for tool failures
                standardized = create_standardized_response(
                    success=False,
                    error_code=error_code,
                    error_message=error_message,
                    error_details=error_details,
                    api_endpoint="tool_execution"
                )
                
                return {
                    "statusCode": status_code,
                    "body": json.dumps(standardized.to_dict(), default=str, indent=2),
                    "headers": {
                        "Content-Type": "application/json",
                        "Access-Control-Allow-Origin": "*",
                    }
                }

        except Exception as e:
            log_ctx.set_error_code("LAMBDA_HANDLER_ERROR")
            log_ctx.log_error(
                f"Lambda handler error: {str(e)}",
                exception_type=type(e).__name__
            )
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

    # Tool 5: resolve_protein_identifiers - has identifiers parameter (check first for specificity)
    if "identifiers" in event_keys:
        return "resolve_protein_identifiers"

    # Tool 3: get_network_data - has proteins and network_type parameters
    if "proteins" in event_keys and "network_type" in event_keys:
        return "get_network_data"

    # Tool 1: search_protein_interactions - has proteins parameter and limit
    if "proteins" in event_keys and "limit" in event_keys:
        return "search_protein_interactions"

    # Check for specific parameter combinations to distinguish between enrichment and annotations
    if "proteins" in event_keys:
        # If only proteins and species are provided, default to annotations
        # This is the most common case for simple protein queries
        if len(event_keys) <= 2 and all(key in ["proteins", "species"] for key in event_keys):
            return "get_protein_annotations"
        
        # If there are additional parameters that suggest enrichment analysis
        # (like requesting specific analysis types), use enrichment
        enrichment_indicators = ["analysis_type", "enrichment_type", "pathways", "go_terms"]
        if any(indicator in event_keys for indicator in enrichment_indicators):
            return "get_functional_enrichment"
        
        # Default to functional enrichment for multi-protein queries (2+ proteins)
        proteins = event.get("proteins", [])
        if isinstance(proteins, list) and len(proteins) >= 2:
            return "get_functional_enrichment"
        
        # Single protein queries default to annotations
        return "get_protein_annotations"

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

    logger.warning(
        f"Could not parse tool invocation from event. Keys: {list(event.keys())}"
    )
    return tool_name, parameters


def route_tool_call(tool_name: str, parameters: Dict[str, Any]) -> Dict[str, Any]:
    """
    Route tool calls to the appropriate STRING search function

    Args:
        tool_name: Name of the tool to invoke
        parameters: Parameters for the tool

    Returns:
        Dict: Tool execution result
    """
    # Normalize tool name (remove prefixes that might be added by Agentcore)
    normalized_tool_name = tool_name.replace("StringProteinDBTool___", "").replace(
        "StringProteinDBTool_", ""
    )

    with LogContext(
        operation="route_tool_call",
        tool_name=normalized_tool_name,
        parameters=parameters
    ) as log_ctx:
        log_ctx.log_info(
            f"Routing tool call to {normalized_tool_name}",
            original_tool_name=tool_name,
            normalized_tool_name=normalized_tool_name
        )

        try:
            if normalized_tool_name == "search_protein_interactions":
                return string_tool.search_protein_interactions(
                    proteins=parameters.get("proteins", []),
                    species=int(parameters.get("species", DEFAULT_SPECIES)),
                    limit=int(parameters.get("limit", 10)),
                )
            elif normalized_tool_name == "get_functional_enrichment":
                return string_tool.get_functional_enrichment(
                    proteins=parameters.get("proteins", []),
                    species=int(parameters.get("species", DEFAULT_SPECIES)),
                )
            elif normalized_tool_name == "get_network_data":
                return string_tool.get_network_data(
                    proteins=parameters.get("proteins", []),
                    species=int(parameters.get("species", DEFAULT_SPECIES)),
                    network_type=parameters.get("network_type", "functional"),
                )
            elif normalized_tool_name == "get_protein_annotations":
                return string_tool.get_protein_annotations(
                    proteins=parameters.get("proteins", []),
                    species=int(parameters.get("species", DEFAULT_SPECIES)),
                )
            elif normalized_tool_name == "resolve_protein_identifiers":
                return string_tool.resolve_protein_identifiers(
                    identifiers=parameters.get("identifiers", []),
                    species=int(parameters.get("species", DEFAULT_SPECIES)),
                )
            else:
                return {
                    "success": False,
                    "error": f"Unknown tool: {normalized_tool_name}",
                    "available_tools": [
                        "search_protein_interactions",
                        "get_functional_enrichment",
                        "get_network_data",
                        "get_protein_annotations",
                        "resolve_protein_identifiers",
                    ],
                }

        except ValueError as e:
            # Handle parameter conversion errors (like invalid species)
            error_msg = str(e)
            if "invalid literal for int()" in error_msg and "species" in parameters:
                log_ctx.set_error_code("INVALID_SPECIES")
                log_ctx.log_error(f"Species validation failed: {error_msg}")
                return create_validation_error_response(
                    message=f"Species must be a valid integer, got: {parameters.get('species')}",
                    provided_value=parameters.get("species"),
                    expected_format="integer (NCBI taxonomy ID)",
                    api_endpoint=normalized_tool_name,
                    query_parameters=parameters,
                    error_code="INVALID_SPECIES"
                ).to_dict()
            else:
                log_ctx.set_error_code("TOOL_ROUTING_ERROR")
                log_ctx.log_error(
                    f"Tool routing error: {error_msg}",
                    exception_type=type(e).__name__,
                    normalized_tool_name=normalized_tool_name
                )
                return {
                    "success": False,
                    "error": {"code": "TOOL_ROUTING_ERROR", "message": f"Tool execution failed: {error_msg}"},
                    "tool_name": normalized_tool_name,
                    "parameters": parameters,
                }
        except Exception as e:
            log_ctx.set_error_code("TOOL_ROUTING_ERROR")
            log_ctx.log_error(
                f"Tool routing error: {str(e)}",
                exception_type=type(e).__name__,
                normalized_tool_name=normalized_tool_name
            )
            return {
                "success": False,
                "error": {"code": "TOOL_ROUTING_ERROR", "message": f"Tool execution failed: {str(e)}"},
                "tool_name": normalized_tool_name,
                "parameters": parameters,
            }


# Response Formatting Functions

def create_standardized_response(
    success: bool,
    data: Optional[Dict[str, Any]] = None,
    error_code: Optional[str] = None,
    error_message: Optional[str] = None,
    error_details: Optional[Dict[str, Any]] = None,
    api_endpoint: str = "unknown",
    species: Optional[int] = None,
    query_parameters: Optional[Dict[str, Any]] = None
) -> StringAPIResponse:
    """
    Create a standardized response using the StringAPIResponse model
    
    Args:
        success: Whether the operation was successful
        data: Response data (for success responses)
        error_code: Error code (for error responses)
        error_message: Error message (for error responses)
        error_details: Additional error details (for error responses)
        api_endpoint: The API endpoint that was called
        species: Species ID if applicable
        query_parameters: Parameters used in the query
    
    Returns:
        StringAPIResponse object
    """
    # Create metadata
    metadata = ResponseMetadata(
        timestamp=datetime.now(timezone.utc).isoformat(),
        api_endpoint=api_endpoint,
        species=species,
        query_parameters=query_parameters or {},
        api_version="string-db-v11.5",
        tool_version="1.0.0"
    )
    
    if success:
        return StringAPIResponse.success_response(data=data, metadata=metadata)
    else:
        error_info = ErrorInfo(
            code=error_code or "UNKNOWN_ERROR",
            message=error_message or "An unknown error occurred",
            details=error_details
        )
        return StringAPIResponse.error_response(error=error_info, metadata=metadata)


def create_validation_error_response(
    message: str,
    provided_value: Any = None,
    expected_format: Optional[str] = None,
    suggestions: Optional[List[str]] = None,
    api_endpoint: str = "unknown",
    query_parameters: Optional[Dict[str, Any]] = None,
    error_code: str = "VALIDATION_ERROR"
) -> StringAPIResponse:
    """
    Create a standardized validation error response
    
    Args:
        message: The validation error message
        provided_value: The value that failed validation
        expected_format: Description of expected format
        suggestions: List of suggested corrections
        api_endpoint: The API endpoint that was called
        query_parameters: Parameters used in the query
        error_code: Specific validation error code
    
    Returns:
        StringAPIResponse object with validation error
    """
    error_details = {}
    if provided_value is not None:
        error_details["provided_value"] = provided_value
    if expected_format:
        error_details["expected_format"] = expected_format
    if suggestions:
        error_details["suggestions"] = suggestions
    
    return create_standardized_response(
        success=False,
        error_code=error_code,
        error_message=message,
        error_details=error_details if error_details else None,
        api_endpoint=api_endpoint,
        query_parameters=query_parameters
    )


def create_api_error_response(
    message: str,
    api_endpoint: str,
    status_code: Optional[int] = None,
    response_text: Optional[str] = None,
    query_parameters: Optional[Dict[str, Any]] = None,
    error_code: str = "API_ERROR"
) -> StringAPIResponse:
    """
    Create a standardized API error response
    
    Args:
        message: The API error message
        api_endpoint: The API endpoint that was called
        status_code: HTTP status code from the API
        response_text: Response text from the API
        query_parameters: Parameters used in the query
        error_code: Specific API error code
    
    Returns:
        StringAPIResponse object with API error
    """
    error_details = {}
    if status_code is not None:
        error_details["status_code"] = status_code
    if response_text:
        error_details["api_response"] = response_text[:500]  # Truncate long responses
    
    return create_standardized_response(
        success=False,
        error_code=error_code,
        error_message=message,
        error_details=error_details if error_details else None,
        api_endpoint=api_endpoint,
        query_parameters=query_parameters
    )


def create_success_response(result: Dict[str, Any], original_event: Dict[str, Any]) -> Dict[str, Any]:
    """
    Create a success response in the format expected by Agentcore Gateway

    Args:
        result: The tool execution result
        original_event: The original event for context

    Returns:
        Formatted success response
    """
    # If result is already a StringAPIResponse, convert it
    if isinstance(result, StringAPIResponse):
        response_body = result.to_dict()
    elif isinstance(result, dict) and "success" in result:
        # Convert legacy dict response to standardized format
        if result.get("success"):
            standardized = create_standardized_response(
                success=True,
                data=result.get("data", result),
                api_endpoint=result.get("metadata", {}).get("api_endpoint", "unknown"),
                species=result.get("metadata", {}).get("species"),
                query_parameters=result.get("metadata", {}).get("query_parameters", {})
            )
            response_body = standardized.to_dict()
        else:
            standardized = create_standardized_response(
                success=False,
                error_code="TOOL_ERROR",
                error_message=result.get("error", "Tool execution failed"),
                api_endpoint=result.get("metadata", {}).get("api_endpoint", "unknown"),
                query_parameters=result.get("metadata", {}).get("query_parameters", {})
            )
            response_body = standardized.to_dict()
    else:
        # Wrap raw result in standardized format
        standardized = create_standardized_response(
            success=True,
            data=result,
            api_endpoint="unknown"
        )
        response_body = standardized.to_dict()
    
    return {
        "statusCode": 200,
        "body": json.dumps(response_body, default=str, indent=2),
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*",
        }
    }


def create_error_response(error_message: str, original_event: Dict[str, Any]) -> Dict[str, Any]:
    """
    Create an error response in the format expected by Agentcore Gateway

    Args:
        error_message: The error message
        original_event: The original event for context

    Returns:
        Formatted error response
    """
    # Create standardized error response
    standardized = create_standardized_response(
        success=False,
        error_code="HANDLER_ERROR",
        error_message=error_message,
        error_details={
            "event_keys": list(original_event.keys()) if original_event else []
        },
        api_endpoint="handler"
    )
    
    return {
        "statusCode": 400,
        "body": json.dumps(standardized.to_dict(), default=str, indent=2),
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*",
        }
    }