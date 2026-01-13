#!/usr/bin/env python3
"""
Script to create ChEMBL schema for LLM guidance.
This schema will be used by the LLM to generate appropriate ChEMBL API calls.
"""

import pickle
import os

def create_chembl_schema():
    """Create comprehensive ChEMBL API schema for LLM guidance."""
    
    chembl_schema = {
        "base_url": "https://www.ebi.ac.uk/chembl/api/data",
        "web_url": "https://www.ebi.ac.uk/chembl",
        "version": "29",
        "description": "ChEMBL is a manually curated database of bioactive molecules with drug-like properties",
        
        "categories": {
            "molecules": {
                "description": "Chemical compounds and their properties",
                "endpoints": {
                    "GET /molecule": {
                        "description": "Search for molecules/compounds",
                        "required_params": [],
                        "optional_params": [
                            "molecule_chembl_id",
                            "molecule_synonyms__molecule_synonym__icontains",
                            "molecule_type",
                            "max_phase",
                            "limit",
                            "offset",
                            "format"
                        ],
                        "example": "/molecule?molecule_synonyms__molecule_synonym__icontains=aspirin&limit=10",
                        "common_searches": [
                            "Search by name: molecule_synonyms__molecule_synonym__icontains=aspirin",
                            "Search by ChEMBL ID: molecule_chembl_id=CHEMBL25",
                            "Filter by development phase: max_phase=4"
                        ]
                    },
                    "GET /molecule/{chembl_id}": {
                        "description": "Get detailed information for a specific molecule",
                        "required_params": ["chembl_id"],
                        "optional_params": ["format"],
                        "example": "/molecule/CHEMBL25",
                        "note": "Use this for detailed compound information"
                    }
                }
            },
            
            "targets": {
                "description": "Biological targets (proteins, organisms, etc.)",
                "endpoints": {
                    "GET /target": {
                        "description": "Search for biological targets",
                        "required_params": [],
                        "optional_params": [
                            "target_chembl_id",
                            "pref_name__icontains",
                            "target_type",
                            "organism",
                            "limit",
                            "offset",
                            "format"
                        ],
                        "example": "/target?pref_name__icontains=HER2&organism=Homo%20sapiens",
                        "common_searches": [
                            "Search by name: pref_name__icontains=HER2",
                            "Filter by type: target_type=SINGLE PROTEIN",
                            "Filter by organism: organism=Homo sapiens"
                        ]
                    },
                    "GET /target/{chembl_id}": {
                        "description": "Get detailed information for a specific target",
                        "required_params": ["chembl_id"],
                        "optional_params": ["format"],
                        "example": "/target/CHEMBL2095173",
                        "note": "Use this for detailed target information"
                    }
                }
            },
            
            "activities": {
                "description": "Bioactivity measurements and assay results",
                "endpoints": {
                    "GET /activity": {
                        "description": "Search bioactivity data",
                        "required_params": [],
                        "optional_params": [
                            "molecule_chembl_id",
                            "target_chembl_id",
                            "assay_chembl_id",
                            "standard_type",
                            "standard_relation",
                            "standard_value__gte",
                            "standard_value__lte",
                            "limit",
                            "offset",
                            "format"
                        ],
                        "example": "/activity?target_chembl_id=CHEMBL2095173&standard_type=IC50&limit=50",
                        "common_searches": [
                            "Activities for compound: molecule_chembl_id=CHEMBL25",
                            "Activities for target: target_chembl_id=CHEMBL2095173",
                            "Filter by activity type: standard_type=IC50",
                            "Value range: standard_value__gte=1&standard_value__lte=1000"
                        ]
                    }
                }
            },
            
            "assays": {
                "description": "Assay information and experimental details",
                "endpoints": {
                    "GET /assay": {
                        "description": "Search assay information",
                        "required_params": [],
                        "optional_params": [
                            "assay_chembl_id",
                            "target_chembl_id",
                            "assay_type",
                            "assay_organism",
                            "limit",
                            "offset",
                            "format"
                        ],
                        "example": "/assay?target_chembl_id=CHEMBL2095173&assay_type=B",
                        "common_searches": [
                            "Assays for target: target_chembl_id=CHEMBL2095173",
                            "Filter by type: assay_type=B (binding assay)"
                        ]
                    },
                    "GET /assay/{chembl_id}": {
                        "description": "Get detailed information for a specific assay",
                        "required_params": ["chembl_id"],
                        "optional_params": ["format"],
                        "example": "/assay/CHEMBL1217643"
                    }
                }
            },
            
            "mechanism": {
                "description": "Mechanism of action information for approved drugs",
                "endpoints": {
                    "GET /mechanism": {
                        "description": "Search drug mechanism of action data",
                        "required_params": [],
                        "optional_params": [
                            "molecule_chembl_id",
                            "target_chembl_id",
                            "mechanism_of_action",
                            "mechanism_of_action__icontains",
                            "action_type",
                            "limit",
                            "offset",
                            "format"
                        ],
                        "example": "/mechanism?molecule_chembl_id=CHEMBL998&limit=10",
                        "common_searches": [
                            "Mechanisms for compound: molecule_chembl_id=CHEMBL998 (returns Histamine H1 receptor antagonist)",
                            "Mechanisms for target: target_chembl_id=CHEMBL231 (Histamine H1 receptor)",
                            "Filter by action type: action_type=ANTAGONIST",
                            "Search by mechanism text: mechanism_of_action__icontains=receptor",
                            "Combined search: mechanism_of_action__icontains=Histamine&action_type=ANTAGONIST"
                        ]
                    },
                    "GET /mechanism/{mechanism_id}": {
                        "description": "Get detailed information for a specific mechanism",
                        "required_params": ["mechanism_id"],
                        "optional_params": ["format"],
                        "example": "/mechanism/1234"
                    }
                }
            },
            
            "chembl_id_lookup": {
                "description": "Look up ChEMBL ID entity type and basic information",
                "endpoints": {
                    "GET /chembl_id_lookup/{chembl_id}": {
                        "description": "Determine the entity type of a ChEMBL ID and get basic info",
                        "required_params": ["chembl_id"],
                        "optional_params": ["format"],
                        "example": "/chembl_id_lookup/CHEMBL25",
                        "note": "Useful for determining if an ID is a molecule, target, assay, etc."
                    },
                    "GET /chembl_id_lookup": {
                        "description": "Batch lookup of multiple ChEMBL IDs",
                        "required_params": [],
                        "optional_params": [
                            "chembl_id__in",
                            "limit",
                            "offset",
                            "format"
                        ],
                        "example": "/chembl_id_lookup?chembl_id__in=CHEMBL25,CHEMBL59,CHEMBL2095173",
                        "common_searches": [
                            "Batch lookup: chembl_id__in=CHEMBL25,CHEMBL59,CHEMBL2095173"
                        ]
                    }
                }
            }
        },
        
        "common_parameters": {
            "limit": {
                "description": "Number of results to return",
                "type": "integer",
                "default": 20,
                "max": 1000
            },
            "offset": {
                "description": "Number of results to skip",
                "type": "integer",
                "default": 0
            },
            "format": {
                "description": "Response format",
                "type": "string",
                "options": ["json", "xml"],
                "default": "json"
            }
        },
        
        "activity_types": [
            "IC50", "EC50", "Ki", "Kd", "AC50", "CC50", "LC50", "LD50",
            "MIC", "Potency", "Inhibition", "Activity", "Ratio"
        ],
        
        "target_types": [
            "SINGLE PROTEIN", "PROTEIN COMPLEX", "PROTEIN FAMILY",
            "CELL-LINE", "TISSUE", "ORGANISM", "CHIMERIC PROTEIN",
            "SELECTIVITY GROUP", "UNKNOWN"
        ],
        
        "molecule_types": [
            "Small molecule", "Protein", "Antibody", "Oligosaccharide",
            "Oligonucleotide", "Cell", "Unknown"
        ],
        
        "common_queries": [
            {
                "description": "Find compounds by name or synonym",
                "example": "Find information about aspirin",
                "endpoint": "/molecule?molecule_synonyms__molecule_synonym__icontains=aspirin"
            },
            {
                "description": "Get compound details by ChEMBL ID",
                "example": "Get details for CHEMBL25",
                "endpoint": "/molecule/CHEMBL25"
            },
            {
                "description": "Search targets by name",
                "example": "Find HER2 targets",
                "endpoint": "/target?pref_name__icontains=HER2"
            },
            {
                "description": "Get bioactivity data for a compound",
                "example": "Get activities for aspirin (CHEMBL25)",
                "endpoint": "/activity?molecule_chembl_id=CHEMBL25"
            },
            {
                "description": "Get bioactivity data for a target",
                "example": "Get IC50 values for HER2",
                "endpoint": "/activity?target_chembl_id=CHEMBL2095173&standard_type=IC50"
            },
            {
                "description": "Find kinase inhibitors",
                "example": "Find compounds targeting kinases",
                "endpoint": "/target?pref_name__icontains=kinase"
            },
            {
                "description": "Get mechanism of action for a drug",
                "example": "Get mechanism for CHEMBL998 (Histamine H1 receptor antagonist)",
                "endpoint": "/mechanism?molecule_chembl_id=CHEMBL998"
            },
            {
                "description": "Search mechanisms by action description",
                "example": "Find muscarinic acetylcholine receptor antagonists",
                "endpoint": "/mechanism?mechanism_of_action__icontains=Muscarinic%20acetylcholine%20receptor&action_type=ANTAGONIST"
            },
            {
                "description": "Search mechanisms by drug name",
                "example": "Find mechanisms containing 'trastuzumab' or 'herceptin'",
                "endpoint": "/mechanism?mechanism_of_action__icontains=trastuzumab"
            },
            {
                "description": "Look up ChEMBL ID type",
                "example": "Determine what type of entity CHEMBL25 is",
                "endpoint": "/chembl_id_lookup/CHEMBL25"
            },
            {
                "description": "Batch lookup multiple ChEMBL IDs",
                "example": "Look up multiple IDs at once",
                "endpoint": "/chembl_id_lookup?chembl_id__in=CHEMBL25,CHEMBL59,CHEMBL2095173"
            }
        ],
        
        "mechanism_action_types": [
            "INHIBITOR", "ANTAGONIST", "AGONIST", "ACTIVATOR", 
            "BLOCKER", "MODULATOR", "SUBSTRATE", "BINDER"
        ],
        
        "notes": {
            "search_tips": [
                "Use __icontains for case-insensitive partial matching",
                "Combine multiple filters with & for AND logic",
                "Use standard_value__gte and standard_value__lte for value ranges",
                "Always specify limit to control result size",
                "Use offset for pagination",
                "Use chembl_id_lookup to determine entity type before detailed queries",
                "Mechanism data is available for approved drugs with known MOA",
                "For mechanism queries, use mechanism_of_action__icontains to search by description",
                "When searching for drug mechanisms, try both drug name and target name in mechanism_of_action__icontains",
                "For Herceptin/trastuzumab, search: mechanism_of_action__icontains=HER2 or mechanism_of_action__icontains=trastuzumab"
            ],
            "rate_limits": "ChEMBL API has rate limits - add delays between requests",
            "batch_processing": "For multiple IDs, make separate requests with delays",
            "id_lookup_usage": "Use chembl_id_lookup first to determine if ID is molecule, target, or assay"
        }
    }
    
    return chembl_schema

def save_schema():
    """Save the ChEMBL schema as a pickle file."""
    schema = create_chembl_schema()
    
    # Ensure the schema_db directory exists
    schema_dir = os.path.join(os.path.dirname(__file__), "schema_db")
    os.makedirs(schema_dir, exist_ok=True)
    
    # Save the schema
    schema_path = os.path.join(schema_dir, "chembl.pkl")
    with open(schema_path, "wb") as f:
        pickle.dump(schema, f)
    
    print(f"ChEMBL schema saved to: {schema_path}")
    print(f"Schema contains {len(schema['categories'])} categories")
    print(f"Common queries: {len(schema['common_queries'])}")

if __name__ == "__main__":
    save_schema()