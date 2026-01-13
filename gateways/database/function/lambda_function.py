import json
import sys
import os
import boto3

# Add the current directory to the path to import database functions
sys.path.append(os.path.dirname(__file__))

# Import all the database query functions
from database import (
    query_uniprot,
    query_alphafold,
    query_interpro,
    query_pdb,
    query_pdb_identifiers,
    query_kegg,
    query_stringdb,
    query_iucn,
    query_paleobiology,
    query_jaspar,
    query_worms,
    query_cbioportal,
    query_clinvar,
    query_geo,
    query_dbsnp,
    query_ucsc,
    query_ensembl,
    query_opentarget,
    query_monarch,
    query_openfda,
    query_clinicaltrials,
    query_gwas_catalog,
    query_gnomad,
    query_reactome,
    query_regulomedb,
    query_pubmed,
    query_pride,
    query_gtopdb,
    query_remap,
    query_mpd,
    query_emdb,
    query_synapse,
    query_chembl,
    query_uspto,
    query_faers
)

# Initialize Lambda client for PubMed invocations
lambda_client = boto3.client('lambda')
PUBMED_LAMBDA_ARN = os.environ.get('PUBMED_LAMBDA_ARN', 'arn:aws:lambda:us-east-1:366950153493:function:agentcore-pubmed-search-tool-test')

def lambda_handler(event, context):
    """
    Lambda handler for the Database Gateway.
    
    This function routes requests to the appropriate database query function
    based on the tool name specified in the context.
    """
    try:
        # Get the tool name from the context
        tool_name = context.client_context.custom['bedrockAgentCoreToolName']
        print(f"Tool name: {tool_name}")
        print(f"Event: {event}")
        
        # Remove any prefix from tool name if present
        delimiter = "___"
        if delimiter in tool_name:
            tool_name = tool_name[tool_name.index(delimiter) + len(delimiter):]
        
        print(f"Processed tool name: {tool_name}")
        
        # Route to the appropriate function based on tool name
        if tool_name == 'query_uniprot':
            result = query_uniprot(
                prompt=event.get('prompt'),
                endpoint=event.get('endpoint'),
                max_results=event.get('max_results', 5)
            )
        elif tool_name == 'query_alphafold':
            result = query_alphafold(
                uniprot_id=event.get('uniprot_id'),
                endpoint=event.get('endpoint', 'prediction'),
                residue_range=event.get('residue_range'),
                download=event.get('download', False),
                output_dir=event.get('output_dir'),
                file_format=event.get('file_format', 'pdb'),
                model_version=event.get('model_version', 'v4'),
                model_number=event.get('model_number', 1)
            )
        elif tool_name == 'query_interpro':
            result = query_interpro(
                prompt=event.get('prompt'),
                endpoint=event.get('endpoint')
            )
        elif tool_name == 'query_pdb':
            result = query_pdb(
                prompt=event.get('prompt'),
                query=event.get('query')
            )
        elif tool_name == 'query_pdb_identifiers':
            result = query_pdb_identifiers(
                identifiers=event.get('identifiers'),
                return_type=event.get('return_type', 'entry'),
                download=event.get('download', False),
                attributes=event.get('attributes')
            )
        elif tool_name == 'query_kegg':
            result = query_kegg(
                prompt=event.get('prompt'),
                endpoint=event.get('endpoint'),
                verbose=event.get('verbose', True)
            )
        elif tool_name == 'query_stringdb':
            result = query_stringdb(
                prompt=event.get('prompt'),
                endpoint=event.get('endpoint')
            )
        elif tool_name == 'query_iucn':
            result = query_iucn(
                prompt=event.get('prompt'),
                endpoint=event.get('endpoint')
            )
        elif tool_name == 'query_paleobiology':
            result = query_paleobiology(
                prompt=event.get('prompt'),
                endpoint=event.get('endpoint')
            )
        elif tool_name == 'query_jaspar':
            result = query_jaspar(
                prompt=event.get('prompt'),
                endpoint=event.get('endpoint')
            )
        elif tool_name == 'query_worms':
            result = query_worms(
                prompt=event.get('prompt'),
                endpoint=event.get('endpoint')
            )
        elif tool_name == 'query_cbioportal':
            result = query_cbioportal(
                prompt=event.get('prompt'),
                endpoint=event.get('endpoint')
            )
        elif tool_name == 'query_clinvar':
            result = query_clinvar(
                prompt=event.get('prompt'),
                search_term=event.get('search_term')
            )
        elif tool_name == 'query_geo':
            result = query_geo(
                prompt=event.get('prompt'),
                search_term=event.get('search_term')
            )
        elif tool_name == 'query_dbsnp':
            result = query_dbsnp(
                prompt=event.get('prompt'),
                search_term=event.get('search_term')
            )
        elif tool_name == 'query_ucsc':
            result = query_ucsc(
                prompt=event.get('prompt'),
                endpoint=event.get('endpoint')
            )
        elif tool_name == 'query_ensembl':
            result = query_ensembl(
                prompt=event.get('prompt'),
                endpoint=event.get('endpoint')
            )
        elif tool_name == 'query_opentarget':
            result = query_opentarget(
                prompt=event.get('prompt'),
                query=event.get('query')
            )
        elif tool_name == 'query_monarch':
            result = query_monarch(
                prompt=event.get('prompt'),
                endpoint=event.get('endpoint')
            )
        elif tool_name == 'query_openfda':
            result = query_openfda(
                prompt=event.get('prompt'),
                endpoint=event.get('endpoint')
            )
        elif tool_name == 'query_clinicaltrials':
            result = query_clinicaltrials(
                prompt=event.get('prompt'),
                endpoint=event.get('endpoint'),
                term=event.get('term'),
                status=event.get('status'),
                condition=event.get('condition'),
                intervention=event.get('intervention'),
                location=event.get('location'),
                phase=event.get('phase'),
                page_size=event.get('page_size', 10),
                max_pages=event.get('max_pages', 1),
                page_token=event.get('page_token'),
                verbose=event.get('verbose', True)
            )
        elif tool_name == 'query_gwas_catalog':
            result = query_gwas_catalog(
                prompt=event.get('prompt'),
                endpoint=event.get('endpoint')
            )
        elif tool_name == 'query_gnomad':
            result = query_gnomad(
                prompt=event.get('prompt'),
                gene_symbol=event.get('gene_symbol'),
                variant_id=event.get('variant_id')
            )
        elif tool_name == 'query_reactome':
            result = query_reactome(
                prompt=event.get('prompt'),
                endpoint=event.get('endpoint')
            )
        elif tool_name == 'query_regulomedb':
            result = query_regulomedb(
                prompt=event.get('prompt'),
                endpoint=event.get('endpoint')
            )
        elif tool_name == 'query_pride':
            result = query_pride(
                prompt=event.get('prompt'),
                endpoint=event.get('endpoint')
            )
        elif tool_name == 'query_gtopdb':
            result = query_gtopdb(
                prompt=event.get('prompt'),
                endpoint=event.get('endpoint')
            )
        elif tool_name == 'query_remap':
            result = query_remap(
                prompt=event.get('prompt'),
                endpoint=event.get('endpoint')
            )
        elif tool_name == 'query_mpd':
            result = query_mpd(
                prompt=event.get('prompt'),
                endpoint=event.get('endpoint')
            )
        elif tool_name == 'query_emdb':
            result = query_emdb(
                prompt=event.get('prompt'),
                endpoint=event.get('endpoint')
            )
        elif tool_name == 'query_synapse':
            result = query_synapse(
                prompt=event.get('prompt'),
                query_term=event.get('query_term'),
                return_fields=event.get('return_fields', ["name", "node_type", "description"]),
                max_results=event.get('max_results', 20),
                query_type=event.get('query_type', 'file'),
                verbose=event.get('verbose', True)
            )
        elif tool_name == 'query_chembl':
            result = query_chembl(
                prompt=event.get('prompt'),
                endpoint=event.get('endpoint'),
                query=event.get('query'),
                chembl_id=event.get('chembl_id'),
                target_chembl_id=event.get('target_chembl_id'),
                molecule_chembl_id=event.get('molecule_chembl_id'),
                assay_chembl_id=event.get('assay_chembl_id'),
                activity_type=event.get('activity_type'),
                target_type=event.get('target_type'),
                organism=event.get('organism'),
                chembl_ids=event.get('chembl_ids'),
                limit=event.get('limit', 25),
                offset=event.get('offset', 0)
            )
        elif tool_name == 'query_uspto':
            result = query_uspto(
                prompt=event.get('prompt'),
                search_query=event.get('search_query'),
                drug_name=event.get('drug_name'),
                inventor_name=event.get('inventor_name'),
                assignee_name=event.get('assignee_name'),
                start_date=event.get('start_date'),
                end_date=event.get('end_date'),
                filing_days_in_past=event.get('filing_days_in_past'),
                limit=event.get('limit', 25)
            )
        elif tool_name == 'query_pubmed':
            result = query_pubmed(
                prompt=event.get('prompt'),
                topic=event.get('topic'),
                drug_name=event.get('drug_name'),
                biomarker=event.get('biomarker'),
                intervention=event.get('intervention'),
                focus_areas=event.get('focus_areas'),
                disease_context=event.get('disease_context'),
                condition=event.get('condition'),
                limit=event.get('limit', 5),
                years_back=event.get('years_back', 5)
            )
        elif tool_name == 'query_faers':
            result = query_faers(
                prompt=event.get('prompt'),
                drug_name=event.get('drug_name'),
                drug_names=event.get('drug_names'),
                adverse_event=event.get('adverse_event'),
                date_range=event.get('date_range'),
                severity_filter=event.get('severity_filter', 'all'),
                age_group=event.get('age_group', 'all'),
                limit=event.get('limit', 50),
                comparison_period=event.get('comparison_period', '2years'),
                include_demographics=event.get('include_demographics', True),
                time_granularity=event.get('time_granularity', 'quarter'),
                event_types=event.get('event_types')
            )
        else:
            return {
                'statusCode': 400,
                'body': json.dumps({
                    'error': f'Unknown tool: {tool_name}',
                    'available_tools': [
                        'query_uniprot', 'query_alphafold', 'query_interpro', 'query_pdb',
                        'query_pdb_identifiers', 'query_kegg', 'query_stringdb', 'query_iucn',
                        'query_paleobiology', 'query_jaspar', 'query_worms', 'query_cbioportal',
                        'query_clinvar', 'query_geo', 'query_dbsnp', 'query_ucsc', 'query_ensembl',
                        'query_opentarget', 'query_monarch', 'query_openfda', 'query_clinicaltrials',
                        'query_gwas_catalog', 'query_gnomad', 'query_reactome', 'query_regulomedb',
                        'query_pride', 'query_gtopdb', 'query_remap', 'query_mpd', 'query_emdb',
                        'query_synapse', 'query_chembl', 'query_uspto', 'query_pubmed', 'query_faers'
                    ]
                })
            }
        
        # Return successful response
        return {
            'statusCode': 200,
            'body': json.dumps(result) if isinstance(result, dict) else str(result)
        }
        
    except Exception as e:
        print(f"Error in lambda_handler: {str(e)}")
        return {
            'statusCode': 500,
            'body': json.dumps({
                'error': f'Internal server error: {str(e)}',
                'tool_name': tool_name if 'tool_name' in locals() else 'unknown'
            })
        }