#!/usr/bin/env python3
"""
Test script for the Genetic Risk Assessment Agent

This script demonstrates how to use the agent to analyze genetic variants
for HER2-positive breast cancer risk assessment.
"""

import os
import sys
import json
import logging
from typing import Dict, List

# Add the current directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from agent import GeneticRiskAssessmentAgent
from config import AgentConfig

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

def test_agent_initialization():
    """Test agent initialization with gateway connection."""
    logger.info("Testing agent initialization...")
    
    try:
        # Use configuration from environment or defaults
        gateway_url = os.getenv('GATEWAY_URL', 'https://example-gateway.amazonaws.com')
        auth_token = os.getenv('AUTH_TOKEN', 'test-token')
        
        agent = GeneticRiskAssessmentAgent(gateway_url, auth_token)
        logger.info("✅ Agent initialized successfully")
        return agent
        
    except Exception as e:
        logger.error(f"❌ Agent initialization failed: {e}")
        return None

def test_her2_variant_analysis(agent: GeneticRiskAssessmentAgent):
    """Test HER2-specific variant analysis."""
    logger.info("Testing HER2 variant analysis...")
    
    # Example HER2/ERBB2 variants
    her2_variants = [
        'rs1136201',   # ERBB2 Ile655Val
        'rs1058808',   # ERBB2 Pro1170Ala  
        'rs2934971',   # ERBB2 regulatory variant
    ]
    
    try:
        results = agent.analyze_her2_variants(her2_variants)
        logger.info(f"✅ Analyzed {len(results)} HER2 variants")
        
        for variant in results:
            logger.info(f"  - {variant.variant_id}: {variant.clinical_significance} (score: {variant.pathogenicity_score})")
        
        return results
        
    except Exception as e:
        logger.error(f"❌ HER2 variant analysis failed: {e}")
        return []

def test_susceptibility_analysis(agent: GeneticRiskAssessmentAgent):
    """Test breast cancer susceptibility variant analysis."""
    logger.info("Testing susceptibility variant analysis...")
    
    # Example susceptibility variants
    susceptibility_variants = [
        'rs80357906',  # BRCA1 pathogenic variant
        'rs80359550',  # BRCA2 pathogenic variant
        'rs1042522',   # TP53 Pro72Arg
        'rs17879961',  # CHEK2 1100delC
        'rs1801516',   # ATM variant
    ]
    
    try:
        results = agent.analyze_breast_cancer_susceptibility_variants(susceptibility_variants)
        logger.info(f"✅ Analyzed {len(results)} susceptibility variants")
        
        for variant in results:
            logger.info(f"  - {variant.gene} {variant.variant_id}: {variant.clinical_significance}")
        
        return results
        
    except Exception as e:
        logger.error(f"❌ Susceptibility analysis failed: {e}")
        return []

def test_comprehensive_analysis(agent: GeneticRiskAssessmentAgent):
    """Test comprehensive risk assessment."""
    logger.info("Testing comprehensive risk assessment...")
    
    # Example patient data
    patient_data = {
        'patient_id': 'TEST_PATIENT_001',
        'variants': [
            'rs1136201',   # ERBB2 variant
            'rs80357906',  # BRCA1 pathogenic
            'rs1042522',   # TP53 variant
            'rs17879961',  # CHEK2 variant
        ],
        'ancestry': 'EUR',
        'clinical_history': {
            'family_history_breast_cancer': True,
            'age_at_diagnosis': 42,
            'hormone_receptor_status': 'ER+/PR+/HER2+',
            'tumor_grade': 'Grade 2',
            'tumor_size': '2.1 cm'
        }
    }
    
    try:
        results = agent.run_comprehensive_analysis(
            patient_id=patient_data['patient_id'],
            patient_variants=patient_data['variants'],
            ancestry=patient_data['ancestry'],
            clinical_history=patient_data['clinical_history']
        )
        
        logger.info("✅ Comprehensive analysis completed")
        
        # Print summary
        summary = results['summary']
        logger.info(f"  - Total variants analyzed: {summary['total_variants_analyzed']}")
        logger.info(f"  - High priority variants: {summary['high_priority_variants']}")
        logger.info(f"  - Risk category: {summary['overall_risk_category']}")
        
        # Print key recommendations
        logger.info("  - Key recommendations:")
        for rec in summary['key_recommendations']:
            logger.info(f"    • {rec}")
        
        return results
        
    except Exception as e:
        logger.error(f"❌ Comprehensive analysis failed: {e}")
        return None

def test_population_risk_assessment(agent: GeneticRiskAssessmentAgent):
    """Test population-specific risk assessment."""
    logger.info("Testing population risk assessment...")
    
    # Create mock variant data for testing
    from agent import VariantAnalysis
    
    mock_variants = [
        VariantAnalysis(
            variant_id='rs1136201',
            gene='ERBB2',
            chromosome='17',
            position=39724469,
            ref_allele='A',
            alt_allele='G',
            clinical_significance='Likely pathogenic',
            pathogenicity_score=0.7,
            population_frequency={'EUR': 0.15, 'AFR': 0.08, 'EAS': 0.22},
            functional_impact='missense_variant',
            evidence_sources=['ClinVar', 'Ensembl'],
            clinical_actionability='Moderate - Genetic counseling recommended'
        ),
        VariantAnalysis(
            variant_id='rs80357906',
            gene='BRCA1',
            chromosome='17',
            position=43124016,
            ref_allele='G',
            alt_allele='A',
            clinical_significance='Pathogenic',
            pathogenicity_score=0.9,
            population_frequency={'EUR': 0.001, 'AFR': 0.0005, 'EAS': 0.0008},
            functional_impact='frameshift_variant',
            evidence_sources=['ClinVar', 'GWAS Catalog'],
            clinical_actionability='High - Consider genetic counseling and enhanced screening'
        )
    ]
    
    try:
        for ancestry in ['EUR', 'AFR', 'EAS']:
            pop_risk = agent.assess_population_risk_factors(mock_variants, ancestry)
            logger.info(f"✅ Population risk assessed for {ancestry}")
            logger.info(f"  - High frequency variants: {len(pop_risk['high_frequency_variants'])}")
            logger.info(f"  - Rare variants: {len(pop_risk['rare_variants'])}")
        
        return True
        
    except Exception as e:
        logger.error(f"❌ Population risk assessment failed: {e}")
        return False

def save_test_results(results: Dict, filename: str = "test_results.json"):
    """Save test results to file."""
    try:
        with open(filename, 'w') as f:
            json.dump(results, f, indent=2, default=str)
        logger.info(f"✅ Results saved to {filename}")
    except Exception as e:
        logger.error(f"❌ Failed to save results: {e}")

def main():
    """Main test function."""
    logger.info("🧬 Starting Genetic Risk Assessment Agent Tests")
    logger.info("=" * 60)
    
    # Test 1: Agent initialization
    agent = test_agent_initialization()
    if not agent:
        logger.error("Cannot proceed without agent initialization")
        return
    
    # Test 2: HER2 variant analysis
    her2_results = test_her2_variant_analysis(agent)
    
    # Test 3: Susceptibility variant analysis  
    susceptibility_results = test_susceptibility_analysis(agent)
    
    # Test 4: Population risk assessment
    population_test = test_population_risk_assessment(agent)
    
    # Test 5: Comprehensive analysis
    comprehensive_results = test_comprehensive_analysis(agent)
    
    # Summary
    logger.info("=" * 60)
    logger.info("🧬 Test Summary:")
    logger.info(f"  ✅ Agent initialization: {'PASS' if agent else 'FAIL'}")
    logger.info(f"  ✅ HER2 analysis: {'PASS' if her2_results else 'FAIL'}")
    logger.info(f"  ✅ Susceptibility analysis: {'PASS' if susceptibility_results else 'FAIL'}")
    logger.info(f"  ✅ Population assessment: {'PASS' if population_test else 'FAIL'}")
    logger.info(f"  ✅ Comprehensive analysis: {'PASS' if comprehensive_results else 'FAIL'}")
    
    # Save results if comprehensive analysis succeeded
    if comprehensive_results:
        save_test_results(comprehensive_results)
    
    logger.info("🧬 Testing completed!")

if __name__ == "__main__":
    # Set up environment variables for testing
    if not os.getenv('GATEWAY_URL'):
        logger.warning("GATEWAY_URL not set - using mock URL for testing")
        os.environ['GATEWAY_URL'] = 'https://mock-gateway.amazonaws.com'
    
    if not os.getenv('AUTH_TOKEN'):
        logger.warning("AUTH_TOKEN not set - using mock token for testing")
        os.environ['AUTH_TOKEN'] = 'mock-auth-token'
    
    main()