#!/usr/bin/env python3
"""
Genetic Risk Assessment Agent for HER2-Positive Breast Cancer

This agent analyzes genomic data from Ensembl and GWAS Catalog to identify 
high-priority pathogenic variants in patients at high risk for HER2-positive breast cancer.

Key capabilities:
- Analyze HER2 (ERBB2) gene variants and their clinical significance
- Identify breast cancer susceptibility variants (BRCA1/2, TP53, CHEK2, ATM)
- Assess population frequencies and ethnic differences
- Prioritize variants based on pathogenicity and clinical actionability
- Generate comprehensive risk assessments for HER2+ breast cancer
"""

import os
import sys
import json
import logging
from typing import Dict, List, Any, Optional
from dataclasses import dataclass
from datetime import datetime

# Strands SDK imports
from strands.models import BedrockModel
from mcp.client.streamable_http import streamablehttp_client 
from strands.tools.mcp.mcp_client import MCPClient
from strands import Agent

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

@dataclass
class VariantAnalysis:
    """Data structure for variant analysis results."""
    variant_id: str
    gene: str
    chromosome: str
    position: int
    ref_allele: str
    alt_allele: str
    clinical_significance: str
    pathogenicity_score: float
    population_frequency: Dict[str, float]
    functional_impact: str
    evidence_sources: List[str]
    clinical_actionability: str

@dataclass
class RiskAssessment:
    """Data structure for patient risk assessment."""
    patient_id: str
    overall_risk_score: float
    risk_category: str  # High, Moderate, Low
    high_priority_variants: List[VariantAnalysis]
    protective_variants: List[VariantAnalysis]
    recommendations: List[str]
    evidence_summary: str

class GeneticRiskAssessmentAgent:
    """
    Strands agent for genetic risk assessment in HER2-positive breast cancer.
    """
    
    def __init__(self, gateway_url: str, auth_token: str, model_id: str = "us.anthropic.claude-3-7-sonnet-20250219-v1:0"):
        """
        Initialize the genetic risk assessment agent.
        
        Args:
            gateway_url: URL of the AgentCore Gateway
            auth_token: Authentication token for gateway access
            model_id: Bedrock model ID to use
        """
        self.gateway_url = gateway_url
        self.auth_token = auth_token
        self.model_id = model_id
        
        # Initialize MCP client for gateway communication
        self.mcp_client = self._create_mcp_client()
        
        # Initialize Bedrock model
        self.model = BedrockModel(
            model_id=model_id,
            temperature=0.3,  # Lower temperature for more consistent analysis
            max_tokens=4096
        )
        
        # Key genes for HER2+ breast cancer analysis
        self.target_genes = {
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
        
        # Initialize agent with tools
        self.agent = None
        self._initialize_agent()
    
    def _create_mcp_client(self) -> MCPClient:
        """Create MCP client for gateway communication."""
        def create_transport():
            return streamablehttp_client(
                self.gateway_url,
                headers={"Authorization": f"Bearer {self.auth_token}"}
            )
        
        return MCPClient(create_transport)
    
    def _initialize_agent(self):
        """Initialize the Strands agent with available tools."""
        try:
            with self.mcp_client:
                # Get available tools from gateway
                tools = self.mcp_client.list_tools_sync()
                
                # Create agent with model and tools
                self.agent = Agent(model=self.model, tools=tools)
                
                logger.info(f"Agent initialized with tools: {self.agent.tool_names}")
                
        except Exception as e:
            logger.error(f"Failed to initialize agent: {e}")
            raise
    
    def analyze_her2_variants(self, patient_variants: List[str]) -> List[VariantAnalysis]:
        """
        Analyze HER2 (ERBB2) specific variants for pathogenicity and clinical significance.
        
        Args:
            patient_variants: List of variant IDs (rsIDs or genomic coordinates)
            
        Returns:
            List of analyzed HER2 variants
        """
        logger.info("Starting HER2 variant analysis...")
        
        her2_variants = []
        
        with self.mcp_client:
            for variant_id in patient_variants:
                try:
                    # Query Ensembl for variant details
                    ensembl_result = self.mcp_client.call_tool_sync(
                        tool_use_id=f"ensembl-{variant_id}",
                        name="DatabaseGateway___query_ensembl",
                        arguments={
                            "query": f"variant {variant_id} ERBB2",
                            "endpoint": "variation"
                        }
                    )
                    
                    # Query ClinVar for clinical significance
                    clinvar_result = self.mcp_client.call_tool_sync(
                        tool_use_id=f"clinvar-{variant_id}",
                        name="DatabaseGateway___query_clinvar",
                        arguments={
                            "query": variant_id,
                            "gene": "ERBB2"
                        }
                    )
                    
                    # Query gnomAD for population frequencies
                    gnomad_result = self.mcp_client.call_tool_sync(
                        tool_use_id=f"gnomad-{variant_id}",
                        name="DatabaseGateway___query_gnomad",
                        arguments={
                            "variant_id": variant_id,
                            "gene": "ERBB2"
                        }
                    )
                    
                    # Process and combine results
                    variant_analysis = self._process_variant_data(
                        variant_id, ensembl_result, clinvar_result, gnomad_result
                    )
                    
                    if variant_analysis:
                        her2_variants.append(variant_analysis)
                        
                except Exception as e:
                    logger.error(f"Error analyzing variant {variant_id}: {e}")
                    continue
        
        return her2_variants
    
    def analyze_breast_cancer_susceptibility_variants(self, patient_variants: List[str]) -> List[VariantAnalysis]:
        """
        Analyze variants in breast cancer susceptibility genes (BRCA1/2, TP53, etc.).
        
        Args:
            patient_variants: List of variant IDs
            
        Returns:
            List of analyzed susceptibility variants
        """
        logger.info("Analyzing breast cancer susceptibility variants...")
        
        susceptibility_variants = []
        
        with self.mcp_client:
            for gene in ['BRCA1', 'BRCA2', 'TP53', 'CHEK2', 'ATM', 'PALB2']:
                try:
                    # Query GWAS Catalog for gene associations
                    gwas_result = self.mcp_client.call_tool_sync(
                        tool_use_id=f"gwas-{gene}",
                        name="DatabaseGateway___query_gwas_catalog",
                        arguments={
                            "query": f"{gene} breast cancer",
                            "trait": "breast carcinoma"
                        }
                    )
                    
                    # Query Ensembl for gene variants
                    ensembl_result = self.mcp_client.call_tool_sync(
                        tool_use_id=f"ensembl-gene-{gene}",
                        name="DatabaseGateway___query_ensembl",
                        arguments={
                            "query": f"gene {gene} variants",
                            "endpoint": "variation"
                        }
                    )
                    
                    # Process gene-specific variants
                    gene_variants = self._process_gene_variants(
                        gene, gwas_result, ensembl_result, patient_variants
                    )
                    
                    susceptibility_variants.extend(gene_variants)
                    
                except Exception as e:
                    logger.error(f"Error analyzing {gene} variants: {e}")
                    continue
        
        return susceptibility_variants
    
    def assess_population_risk_factors(self, variants: List[VariantAnalysis], ancestry: str = "EUR") -> Dict[str, Any]:
        """
        Assess population-specific risk factors for the analyzed variants.
        
        Args:
            variants: List of analyzed variants
            ancestry: Population ancestry code (EUR, AFR, AMR, EAS, SAS)
            
        Returns:
            Population risk assessment
        """
        logger.info(f"Assessing population risk factors for {ancestry} ancestry...")
        
        population_risk = {
            'ancestry': ancestry,
            'high_frequency_variants': [],
            'rare_variants': [],
            'population_specific_risks': [],
            'protective_factors': []
        }
        
        for variant in variants:
            pop_freq = variant.population_frequency.get(ancestry, 0.0)
            
            if pop_freq > 0.05:  # Common variant (>5%)
                population_risk['high_frequency_variants'].append({
                    'variant': variant.variant_id,
                    'gene': variant.gene,
                    'frequency': pop_freq,
                    'impact': variant.clinical_significance
                })
            elif pop_freq < 0.001:  # Rare variant (<0.1%)
                population_risk['rare_variants'].append({
                    'variant': variant.variant_id,
                    'gene': variant.gene,
                    'frequency': pop_freq,
                    'pathogenicity': variant.pathogenicity_score
                })
        
        return population_risk
    
    def generate_risk_assessment(self, patient_id: str, variants: List[VariantAnalysis], 
                               clinical_history: Dict[str, Any] = None) -> RiskAssessment:
        """
        Generate comprehensive risk assessment for HER2+ breast cancer.
        
        Args:
            patient_id: Patient identifier
            variants: List of analyzed variants
            clinical_history: Optional clinical history data
            
        Returns:
            Comprehensive risk assessment
        """
        logger.info(f"Generating risk assessment for patient {patient_id}...")
        
        # Prioritize variants by pathogenicity and clinical actionability
        high_priority = [v for v in variants if v.pathogenicity_score >= 0.8]
        protective = [v for v in variants if v.pathogenicity_score < 0.2 and 'protective' in v.clinical_significance.lower()]
        
        # Calculate overall risk score
        risk_score = self._calculate_risk_score(variants, clinical_history)
        
        # Determine risk category
        if risk_score >= 0.7:
            risk_category = "High"
        elif risk_score >= 0.4:
            risk_category = "Moderate"
        else:
            risk_category = "Low"
        
        # Generate recommendations
        recommendations = self._generate_recommendations(high_priority, risk_category, clinical_history)
        
        # Create evidence summary
        evidence_summary = self._create_evidence_summary(variants, risk_score)
        
        return RiskAssessment(
            patient_id=patient_id,
            overall_risk_score=risk_score,
            risk_category=risk_category,
            high_priority_variants=high_priority,
            protective_variants=protective,
            recommendations=recommendations,
            evidence_summary=evidence_summary
        )
    
    def _process_variant_data(self, variant_id: str, ensembl_data: Dict, 
                            clinvar_data: Dict, gnomad_data: Dict) -> Optional[VariantAnalysis]:
        """Process and combine variant data from multiple sources."""
        try:
            # Extract data from API responses
            ensembl_content = json.loads(ensembl_data['content'][0]['text'])
            clinvar_content = json.loads(clinvar_data['content'][0]['text'])
            gnomad_content = json.loads(gnomad_data['content'][0]['text'])
            
            # Parse variant information
            variant_info = ensembl_content.get('data', {})
            clinical_info = clinvar_content.get('data', {})
            frequency_info = gnomad_content.get('data', {})
            
            return VariantAnalysis(
                variant_id=variant_id,
                gene=variant_info.get('gene', 'Unknown'),
                chromosome=variant_info.get('chromosome', ''),
                position=variant_info.get('position', 0),
                ref_allele=variant_info.get('ref_allele', ''),
                alt_allele=variant_info.get('alt_allele', ''),
                clinical_significance=clinical_info.get('clinical_significance', 'Unknown'),
                pathogenicity_score=self._calculate_pathogenicity_score(clinical_info),
                population_frequency=frequency_info.get('population_frequencies', {}),
                functional_impact=variant_info.get('consequence', 'Unknown'),
                evidence_sources=['Ensembl', 'ClinVar', 'gnomAD'],
                clinical_actionability=self._assess_clinical_actionability(clinical_info)
            )
            
        except Exception as e:
            logger.error(f"Error processing variant data for {variant_id}: {e}")
            return None
    
    def _process_gene_variants(self, gene: str, gwas_data: Dict, 
                             ensembl_data: Dict, patient_variants: List[str]) -> List[VariantAnalysis]:
        """Process variants for a specific gene."""
        gene_variants = []
        
        try:
            gwas_content = json.loads(gwas_data['content'][0]['text'])
            ensembl_content = json.loads(ensembl_data['content'][0]['text'])
            
            # Extract relevant variants from the data
            gwas_variants = gwas_content.get('data', {}).get('variants', [])
            ensembl_variants = ensembl_content.get('data', {}).get('variants', [])
            
            # Process variants that are in the patient's variant list
            for variant_data in gwas_variants + ensembl_variants:
                variant_id = variant_data.get('variant_id', '')
                if variant_id in patient_variants:
                    # Create variant analysis for this gene-specific variant
                    variant_analysis = VariantAnalysis(
                        variant_id=variant_id,
                        gene=gene,
                        chromosome=variant_data.get('chromosome', ''),
                        position=variant_data.get('position', 0),
                        ref_allele=variant_data.get('ref_allele', ''),
                        alt_allele=variant_data.get('alt_allele', ''),
                        clinical_significance=variant_data.get('clinical_significance', 'Unknown'),
                        pathogenicity_score=self._calculate_pathogenicity_score(variant_data),
                        population_frequency=variant_data.get('population_frequencies', {}),
                        functional_impact=variant_data.get('consequence', 'Unknown'),
                        evidence_sources=['GWAS Catalog', 'Ensembl'],
                        clinical_actionability=self._assess_clinical_actionability(variant_data)
                    )
                    gene_variants.append(variant_analysis)
            
        except Exception as e:
            logger.error(f"Error processing {gene} variants: {e}")
        
        return gene_variants
    
    def _calculate_pathogenicity_score(self, variant_data: Dict) -> float:
        """Calculate pathogenicity score based on clinical significance."""
        significance = variant_data.get('clinical_significance', '').lower()
        
        if 'pathogenic' in significance and 'likely' not in significance:
            return 0.9
        elif 'likely pathogenic' in significance:
            return 0.7
        elif 'uncertain' in significance or 'vus' in significance:
            return 0.5
        elif 'likely benign' in significance:
            return 0.3
        elif 'benign' in significance:
            return 0.1
        else:
            return 0.5  # Default for unknown
    
    def _assess_clinical_actionability(self, variant_data: Dict) -> str:
        """Assess clinical actionability of a variant."""
        significance = variant_data.get('clinical_significance', '').lower()
        
        if 'pathogenic' in significance:
            return 'High - Consider genetic counseling and enhanced screening'
        elif 'likely pathogenic' in significance:
            return 'Moderate - Genetic counseling recommended'
        elif 'uncertain' in significance:
            return 'Low - Monitor for updated classifications'
        else:
            return 'Minimal - Standard care protocols'
    
    def _calculate_risk_score(self, variants: List[VariantAnalysis], 
                            clinical_history: Dict[str, Any] = None) -> float:
        """Calculate overall risk score based on variants and clinical history."""
        if not variants:
            return 0.0
        
        # Base score from variants
        variant_scores = [v.pathogenicity_score for v in variants]
        base_score = sum(variant_scores) / len(variant_scores)
        
        # Adjust for clinical history if available
        if clinical_history:
            family_history = clinical_history.get('family_history_breast_cancer', False)
            early_onset = clinical_history.get('age_at_diagnosis', 100) < 50
            
            if family_history:
                base_score += 0.2
            if early_onset:
                base_score += 0.15
        
        return min(base_score, 1.0)  # Cap at 1.0
    
    def _generate_recommendations(self, high_priority_variants: List[VariantAnalysis], 
                                risk_category: str, clinical_history: Dict[str, Any] = None) -> List[str]:
        """Generate clinical recommendations based on risk assessment."""
        recommendations = []
        
        if risk_category == "High":
            recommendations.extend([
                "Genetic counseling strongly recommended",
                "Consider enhanced screening protocols (MRI, earlier mammography)",
                "Discuss risk-reducing strategies with oncologist",
                "Family cascade testing recommended"
            ])
        elif risk_category == "Moderate":
            recommendations.extend([
                "Genetic counseling recommended", 
                "Standard screening with consideration for earlier initiation",
                "Discuss family history with healthcare provider"
            ])
        else:
            recommendations.extend([
                "Standard screening protocols appropriate",
                "Maintain awareness of family history changes"
            ])
        
        # Add variant-specific recommendations
        for variant in high_priority_variants:
            if variant.gene in ['BRCA1', 'BRCA2']:
                recommendations.append(f"BRCA variant detected ({variant.variant_id}) - Consider PARP inhibitor eligibility")
            elif variant.gene == 'TP53':
                recommendations.append(f"TP53 variant detected ({variant.variant_id}) - Avoid radiation-based screening")
        
        return recommendations
    
    def _create_evidence_summary(self, variants: List[VariantAnalysis], risk_score: float) -> str:
        """Create evidence summary for the risk assessment."""
        pathogenic_count = len([v for v in variants if v.pathogenicity_score >= 0.7])
        uncertain_count = len([v for v in variants if 0.3 <= v.pathogenicity_score < 0.7])
        benign_count = len([v for v in variants if v.pathogenicity_score < 0.3])
        
        summary = f"""
        Risk Assessment Evidence Summary:
        
        Overall Risk Score: {risk_score:.2f}
        
        Variant Analysis:
        - {pathogenic_count} pathogenic/likely pathogenic variants
        - {uncertain_count} variants of uncertain significance
        - {benign_count} benign/likely benign variants
        
        Key Findings:
        """
        
        # Add key variant findings
        high_impact_variants = [v for v in variants if v.pathogenicity_score >= 0.8]
        for variant in high_impact_variants[:3]:  # Top 3 high-impact variants
            summary += f"\n- {variant.gene} {variant.variant_id}: {variant.clinical_significance}"
        
        return summary.strip()
    
    def run_comprehensive_analysis(self, patient_id: str, patient_variants: List[str], 
                                 ancestry: str = "EUR", clinical_history: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Run comprehensive genetic risk assessment for HER2+ breast cancer.
        
        Args:
            patient_id: Patient identifier
            patient_variants: List of patient variant IDs
            ancestry: Population ancestry
            clinical_history: Optional clinical history
            
        Returns:
            Complete analysis results
        """
        logger.info(f"Starting comprehensive analysis for patient {patient_id}")
        
        try:
            # Analyze HER2-specific variants
            her2_variants = self.analyze_her2_variants(patient_variants)
            
            # Analyze breast cancer susceptibility variants
            susceptibility_variants = self.analyze_breast_cancer_susceptibility_variants(patient_variants)
            
            # Combine all variants
            all_variants = her2_variants + susceptibility_variants
            
            # Assess population risk factors
            population_risk = self.assess_population_risk_factors(all_variants, ancestry)
            
            # Generate comprehensive risk assessment
            risk_assessment = self.generate_risk_assessment(patient_id, all_variants, clinical_history)
            
            # Compile results
            results = {
                'patient_id': patient_id,
                'analysis_date': datetime.now().isoformat(),
                'her2_variants': [vars(v) for v in her2_variants],
                'susceptibility_variants': [vars(v) for v in susceptibility_variants],
                'population_risk': population_risk,
                'risk_assessment': vars(risk_assessment),
                'summary': {
                    'total_variants_analyzed': len(all_variants),
                    'high_priority_variants': len(risk_assessment.high_priority_variants),
                    'overall_risk_category': risk_assessment.risk_category,
                    'key_recommendations': risk_assessment.recommendations[:3]
                }
            }
            
            logger.info(f"Analysis completed for patient {patient_id}")
            return results
            
        except Exception as e:
            logger.error(f"Error in comprehensive analysis: {e}")
            raise

def main():
    """Main function for testing the agent."""
    # Example usage
    gateway_url = os.getenv('GATEWAY_URL', 'https://your-gateway-url.amazonaws.com')
    auth_token = os.getenv('AUTH_TOKEN', 'your-auth-token')
    
    # Initialize agent
    agent = GeneticRiskAssessmentAgent(gateway_url, auth_token)
    
    # Example patient data
    patient_variants = [
        'rs1801406',  # BRCA1 variant
        'rs144848',   # BRCA2 variant  
        'rs1042522',  # TP53 variant
        'rs17879961', # CHEK2 variant
        'rs1801516'   # ATM variant
    ]
    
    clinical_history = {
        'family_history_breast_cancer': True,
        'age_at_diagnosis': 45,
        'hormone_receptor_status': 'ER+/PR+/HER2+'
    }
    
    # Run analysis
    results = agent.run_comprehensive_analysis(
        patient_id='PATIENT_001',
        patient_variants=patient_variants,
        ancestry='EUR',
        clinical_history=clinical_history
    )
    
    # Print results
    print(json.dumps(results, indent=2))

if __name__ == "__main__":
    main()