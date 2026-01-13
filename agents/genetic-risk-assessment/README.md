# Genetic Risk Assessment Agent for HER2-Positive Breast Cancer

A specialized Strands AI agent that analyzes genomic data from Ensembl and GWAS Catalog to identify high-priority pathogenic variants in patients at high risk for HER2-positive breast cancer.

## Overview

This agent leverages the Bedrock AgentCore Gateway to access comprehensive biomedical databases and perform sophisticated genetic risk assessments. It focuses specifically on HER2-positive breast cancer, analyzing both HER2 receptor variants and broader breast cancer susceptibility genes.

## Key Features

### 🧬 **Comprehensive Variant Analysis**
- **HER2/ERBB2 Analysis**: Detailed analysis of HER2 receptor variants affecting drug response and prognosis
- **Susceptibility Genes**: Analysis of BRCA1/2, TP53, CHEK2, ATM, PALB2, and other key genes
- **Population Genetics**: Assessment of variant frequencies across different ancestries
- **Clinical Significance**: Integration of ClinVar, Ensembl, and GWAS Catalog data

### 🎯 **Risk Stratification**
- **Pathogenicity Scoring**: Evidence-based scoring of variant pathogenicity
- **Risk Categories**: High, Moderate, and Low risk classification
- **Clinical Actionability**: Specific recommendations for each risk level
- **Population-Specific Risk**: Ancestry-adjusted risk assessments

### 📊 **Clinical Integration**
- **Evidence Synthesis**: Combines multiple data sources for comprehensive analysis
- **Actionable Recommendations**: Clinical guidance for genetic counseling and screening
- **Family Risk Assessment**: Cascade testing recommendations
- **Treatment Implications**: Variant-specific therapy considerations

## Architecture

```
┌─────────────────────┐    ┌──────────────────────┐    ┌─────────────────────┐
│   Strands Agent     │    │  AgentCore Gateway   │    │  Biomedical APIs    │
│                     │    │                      │    │                     │
│ ┌─────────────────┐ │    │ ┌──────────────────┐ │    │ ┌─────────────────┐ │
│ │ Risk Assessment │ │◄──►│ │ MCP Protocol     │ │◄──►│ │ Ensembl         │ │
│ │ Engine          │ │    │ │ Handler          │ │    │ │ GWAS Catalog    │ │
│ └─────────────────┘ │    │ └──────────────────┘ │    │ │ ClinVar         │ │
│                     │    │                      │    │ │ gnomAD          │ │
│ ┌─────────────────┐ │    │ ┌──────────────────┐ │    │ │ OpenTargets     │ │
│ │ Variant         │ │    │ │ Authentication   │ │    │ └─────────────────┘ │
│ │ Prioritization  │ │    │ │ & Authorization  │ │    └─────────────────────┘
│ └─────────────────┘ │    │ └──────────────────┘ │
└─────────────────────┘    └──────────────────────┘
```

## Installation

### Prerequisites
- Python 3.8+
- AWS credentials configured
- Access to Bedrock AgentCore Gateway
- Strands SDK

### Setup

1. **Install dependencies:**
```bash
pip install -r requirements.txt
```

2. **Configure environment variables:**
```bash
export GATEWAY_URL="https://your-gateway-url.amazonaws.com"
export AUTH_TOKEN="your-cognito-access-token"
export AWS_REGION="us-west-2"
```

3. **Test the installation:**
```bash
python test_agent.py
```

## Usage

### Basic Usage

```python
from agent import GeneticRiskAssessmentAgent

# Initialize agent
agent = GeneticRiskAssessmentAgent(
    gateway_url="https://your-gateway-url.amazonaws.com",
    auth_token="your-auth-token"
)

# Analyze patient variants
patient_variants = [
    'rs1136201',   # ERBB2 Ile655Val
    'rs80357906',  # BRCA1 pathogenic variant
    'rs1042522',   # TP53 Pro72Arg
]

# Run comprehensive analysis
results = agent.run_comprehensive_analysis(
    patient_id='PATIENT_001',
    patient_variants=patient_variants,
    ancestry='EUR',
    clinical_history={
        'family_history_breast_cancer': True,
        'age_at_diagnosis': 45
    }
)

print(f"Risk Category: {results['risk_assessment']['risk_category']}")
print(f"Recommendations: {results['risk_assessment']['recommendations']}")
```

### Advanced Analysis

```python
# Analyze HER2-specific variants
her2_variants = agent.analyze_her2_variants(['rs1136201', 'rs1058808'])

# Analyze susceptibility genes
susceptibility_variants = agent.analyze_breast_cancer_susceptibility_variants([
    'rs80357906',  # BRCA1
    'rs80359550',  # BRCA2
    'rs17879961'   # CHEK2
])

# Population-specific risk assessment
population_risk = agent.assess_population_risk_factors(
    variants=all_variants,
    ancestry='AFR'  # African ancestry
)
```

## Target Genes

The agent analyzes variants in the following key genes:

### Primary Targets
- **ERBB2 (HER2)**: Primary target for HER2+ breast cancer
- **BRCA1/BRCA2**: Major breast cancer susceptibility genes
- **TP53**: Tumor suppressor gene

### Secondary Targets
- **CHEK2**: Checkpoint kinase 2
- **ATM**: DNA damage response
- **PALB2**: BRCA2 partner
- **CDH1**: E-cadherin
- **PTEN**: Tumor suppressor
- **STK11**: Serine/threonine kinase
- **NBN**: DNA repair
- **RAD51C/D**: Homologous recombination
- **BARD1**: BRCA1 partner

## Risk Assessment Framework

### Pathogenicity Scoring
- **0.9**: Pathogenic variants
- **0.7**: Likely pathogenic variants
- **0.5**: Variants of uncertain significance
- **0.3**: Likely benign variants
- **0.1**: Benign variants

### Risk Categories
- **High Risk (≥0.7)**: Enhanced screening, genetic counseling
- **Moderate Risk (0.4-0.7)**: Standard screening with modifications
- **Low Risk (<0.4)**: Standard screening protocols

### Clinical Actionability
- **High**: Immediate genetic counseling and enhanced screening
- **Moderate**: Genetic counseling recommended
- **Low**: Monitor for classification updates
- **Minimal**: Standard care protocols

## Database Integration

The agent integrates with multiple biomedical databases through the AgentCore Gateway:

### Primary Data Sources
- **Ensembl**: Variant annotations and functional predictions
- **GWAS Catalog**: Genome-wide association study results
- **ClinVar**: Clinical variant interpretations
- **gnomAD**: Population frequency data
- **OpenTargets**: Target-disease associations

### Data Processing
1. **Variant Lookup**: Query databases for variant information
2. **Evidence Integration**: Combine data from multiple sources
3. **Pathogenicity Assessment**: Score variants based on clinical evidence
4. **Population Analysis**: Assess frequency across ancestries
5. **Risk Calculation**: Generate overall risk scores

## Output Format

### Risk Assessment Report
```json
{
  "patient_id": "PATIENT_001",
  "analysis_date": "2024-01-15T10:30:00Z",
  "risk_assessment": {
    "overall_risk_score": 0.75,
    "risk_category": "High",
    "high_priority_variants": [...],
    "recommendations": [
      "Genetic counseling strongly recommended",
      "Consider enhanced screening protocols"
    ]
  },
  "variant_analysis": {
    "her2_variants": [...],
    "susceptibility_variants": [...]
  },
  "population_risk": {
    "ancestry": "EUR",
    "high_frequency_variants": [...],
    "rare_variants": [...]
  }
}
```

## Testing

Run the comprehensive test suite:

```bash
# Basic functionality tests
python test_agent.py

# Individual component tests
python -c "from test_agent import test_her2_variant_analysis; test_her2_variant_analysis(agent)"
```

## Configuration

### Environment Variables
- `GATEWAY_URL`: AgentCore Gateway endpoint
- `AUTH_TOKEN`: Cognito access token
- `MODEL_ID`: Bedrock model identifier
- `AWS_REGION`: AWS region for services

### Agent Configuration
See `config.py` for detailed configuration options including:
- Target gene lists
- Pathogenicity thresholds
- Risk score calculations
- Database tool mappings

## Clinical Considerations

### Genetic Counseling
- High-risk variants require immediate genetic counseling
- Family cascade testing recommendations
- Risk-reducing strategy discussions

### Screening Protocols
- Enhanced screening for high-risk patients
- MRI and earlier mammography considerations
- Personalized screening intervals

### Treatment Implications
- BRCA variant carriers: PARP inhibitor eligibility
- TP53 variants: Radiation therapy considerations
- HER2 variants: Targeted therapy response

## Limitations

- Requires access to AgentCore Gateway and biomedical APIs
- Variant interpretation based on current knowledge (updates needed)
- Population frequencies may not represent all ethnicities
- Clinical decisions should involve genetic counselors

## Support

For technical support or questions:
- Review the test scripts for usage examples
- Check configuration settings in `config.py`
- Ensure proper gateway authentication
- Verify database tool availability

## License

This agent is part of the Target Identification Platform and follows the project's licensing terms.