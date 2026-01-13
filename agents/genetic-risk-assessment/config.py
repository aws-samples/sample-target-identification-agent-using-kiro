"""
Configuration settings for the Genetic Risk Assessment Agent
"""

import os
from typing import Dict, List

class AgentConfig:
    """Configuration class for the genetic risk assessment agent."""
    
    # Gateway configuration
    GATEWAY_URL = os.getenv('GATEWAY_URL', 'https://your-gateway-url.amazonaws.com')
    AUTH_TOKEN = os.getenv('AUTH_TOKEN', '')
    
    # Model configuration
    MODEL_ID = os.getenv('MODEL_ID', 'us.anthropic.claude-3-7-sonnet-20250219-v1:0')
    TEMPERATURE = float(os.getenv('TEMPERATURE', '0.3'))
    MAX_TOKENS = int(os.getenv('MAX_TOKENS', '4096'))
    
    # AWS configuration
    AWS_REGION = os.getenv('AWS_REGION', 'us-west-2')
    
    # Target genes for HER2+ breast cancer analysis
    TARGET_GENES = {
        'ERBB2': 'HER2 receptor - primary target',
        'BRCA1': 'Breast cancer susceptibility gene 1',
        'BRCA2': 'Breast cancer susceptibility gene 2', 
        'TP53': 'Tumor suppressor p53',
        'CHEK2': 'Checkpoint kinase 2',
        'ATM': 'Ataxia telangiectasia mutated',
        'PALB2': 'Partner and localizer of BRCA2',
        'CDH1': 'E-cadherin',
        'PTEN': 'Phosphatase and tensin homolog',
        'STK11': 'Serine/threonine kinase 11',
        'NBN': 'Nibrin',
        'RAD51C': 'RAD51 paralog C',
        'RAD51D': 'RAD51 paralog D',
        'BARD1': 'BRCA1 associated RING domain 1'
    }
    
    # Population ancestry codes
    POPULATION_CODES = {
        'EUR': 'European',
        'AFR': 'African',
        'AMR': 'American',
        'EAS': 'East Asian',
        'SAS': 'South Asian'
    }
    
    # Pathogenicity score thresholds
    PATHOGENICITY_THRESHOLDS = {
        'HIGH': 0.8,
        'MODERATE': 0.5,
        'LOW': 0.2
    }
    
    # Risk score thresholds
    RISK_THRESHOLDS = {
        'HIGH': 0.7,
        'MODERATE': 0.4,
        'LOW': 0.0
    }
    
    # Database tool names (based on gateway configuration)
    DATABASE_TOOLS = {
        'ENSEMBL': 'DatabaseGateway___query_ensembl',
        'GWAS_CATALOG': 'DatabaseGateway___query_gwas_catalog',
        'CLINVAR': 'DatabaseGateway___query_clinvar',
        'GNOMAD': 'DatabaseGateway___query_gnomad',
        'OPENTARGETS': 'DatabaseGateway___query_opentarget'
    }
    
    # Clinical significance mappings
    CLINICAL_SIGNIFICANCE_SCORES = {
        'pathogenic': 0.9,
        'likely_pathogenic': 0.7,
        'uncertain_significance': 0.5,
        'likely_benign': 0.3,
        'benign': 0.1
    }
    
    @classmethod
    def validate_config(cls) -> bool:
        """Validate that required configuration is present."""
        required_vars = ['GATEWAY_URL', 'AUTH_TOKEN']
        
        for var in required_vars:
            if not getattr(cls, var):
                raise ValueError(f"Required configuration {var} is not set")
        
        return True
    
    @classmethod
    def get_database_tool_name(cls, database: str) -> str:
        """Get the full tool name for a database."""
        return cls.DATABASE_TOOLS.get(database.upper(), '')
    
    @classmethod
    def get_pathogenicity_score(cls, clinical_significance: str) -> float:
        """Get pathogenicity score for clinical significance."""
        significance_lower = clinical_significance.lower().replace(' ', '_')
        
        for key, score in cls.CLINICAL_SIGNIFICANCE_SCORES.items():
            if key in significance_lower:
                return score
        
        return 0.5  # Default for unknown