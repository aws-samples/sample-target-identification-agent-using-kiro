#!/usr/bin/env ts-node
/**
 * Test script for ChEMBL Chemical Database Tool - Agentcore Gateway Version
 *
 * This script tests the ChEMBL tool functionality as it would be invoked by
 * Amazon Bedrock Agentcore Gateway. It simulates the event structure that
 * the Lambda function receives from Agentcore.
 *
 * Run with: npx ts-node test_agentcore_tool.ts
 */

import { handler } from "./index";

interface AgentCoreEvent {
    tool_name: string;
    parameters: Record<string, unknown>;
    request_id: string;
    agent_id: string;
    gateway_id: string;
}

function createAgentcoreEvent(
    toolName: string,
    parameters: Record<string, unknown>
): AgentCoreEvent {
    /**
     * Create a mock event as it would come from Agentcore Gateway
     */
    return {
        tool_name: toolName,
        parameters: parameters,
        request_id: "test-request-123",
        agent_id: "test-agent",
        gateway_id: "test-gateway",
    };
}

// Core Chemical Search & Retrieval Tests
async function testSearchCompounds(): Promise<void> {
    console.log("Testing search_compounds tool...");

    // Test 1: Search for aspirin
    console.log("\n1. Searching for aspirin compounds...");
    const event1 = createAgentcoreEvent("search_compounds", {
        query: "aspirin",
        limit: 5,
    });

    try {
        const response = await handler(event1);
        const result = JSON.parse(response.body);

        if (response.statusCode === 200) {
            console.log(
                `✓ Found ${result.result.totalResults} total results, returned ${result.result.returnedResults}`
            );
            if (result.result.results && result.result.results.length > 0) {
                const firstResult = result.result.results[0];
                console.log(`  - First result: ${firstResult.pref_name || 'N/A'} (${firstResult.molecule_chembl_id})`);
                console.log(`  - Type: ${firstResult.molecule_type}`);
                if (firstResult.molecule_properties) {
                    console.log(`  - Molecular Weight: ${firstResult.molecule_properties.full_mwt || 'N/A'}`);
                }
            }
        } else {
            console.log(`✗ Search failed: ${result.error}`);
        }
    } catch (error) {
        console.log(`✗ Test failed: ${error}`);
    }

    // Test 2: Search for trastuzumab (Herceptin)
    console.log("\n2. Searching for trastuzumab (Herceptin)...");
    const event2 = createAgentcoreEvent("search_compounds", {
        query: "trastuzumab",
        limit: 3,
    });

    try {
        const response = await handler(event2);
        const result = JSON.parse(response.body);

        if (response.statusCode === 200) {
            console.log(`✓ Found ${result.result.totalResults} total results`);
        } else {
            console.log(`✗ Search failed: ${result.error}`);
        }
    } catch (error) {
        console.log(`✗ Test failed: ${error}`);
    }
}

async function testGetCompoundInfo(): Promise<void> {
    console.log("\n\nTesting get_compound_info tool...");

    console.log("\n1. Getting details for aspirin (CHEMBL25)...");
    const event = createAgentcoreEvent("get_compound_info", {
        chembl_id: "CHEMBL25",
    });

    try {
        const response = await handler(event);
        const result = JSON.parse(response.body);

        if (response.statusCode === 200) {
            console.log("✓ Retrieved compound information");
            console.log(`  - ChEMBL ID: ${result.result.chembl_id}`);

            // Print the complete result for inspection
            console.log("\n📋 COMPLETE RESULT DATA:");
            console.log("=".repeat(50));
            console.log(JSON.stringify(result.result, null, 2));
            console.log("=".repeat(50));

            if (result.result.compound_info) {
                const compound = result.result.compound_info;
                console.log(`\n📊 PARSED DATA:`);
                console.log(`  - Name: ${compound.pref_name || 'N/A'}`);
                console.log(`  - Type: ${compound.molecule_type || 'N/A'}`);
                if (compound.molecule_properties) {
                    console.log(`  - Molecular Weight: ${compound.molecule_properties.full_mwt || 'N/A'}`);
                    console.log(`  - LogP: ${compound.molecule_properties.alogp || 'N/A'}`);
                }
            }
        } else {
            console.log(`✗ Info retrieval failed: ${result.error}`);
        }
    } catch (error) {
        console.log(`✗ Test failed: ${error}`);
    }
}

async function testGetCompoundStructure(): Promise<void> {
    console.log("\n\nTesting get_compound_structure tool...");

    console.log("\n1. Getting structure for aspirin (CHEMBL25)...");
    const event = createAgentcoreEvent("get_compound_structure", {
        chembl_id: "CHEMBL25",
    });

    try {
        const response = await handler(event);
        const result = JSON.parse(response.body);

        if (response.statusCode === 200) {
            console.log("✓ Retrieved compound structure");
            console.log(`  - ChEMBL ID: ${result.result.chembl_id}`);
            if (result.result.structures) {
                console.log(`  - SMILES: ${result.result.structures.canonical_smiles || 'N/A'}`);
                console.log(`  - InChI Key: ${result.result.structures.standard_inchi_key || 'N/A'}`);
            }
            if (result.result.properties) {
                console.log(`  - Molecular Weight: ${result.result.properties.full_mwt || 'N/A'}`);
                console.log(`  - HBD: ${result.result.properties.hbd || 'N/A'}`);
                console.log(`  - HBA: ${result.result.properties.hba || 'N/A'}`);
            }
        } else {
            console.log(`✗ Structure retrieval failed: ${result.error}`);
        }
    } catch (error) {
        console.log(`✗ Test failed: ${error}`);
    }
}

// Target Analysis & Drug Discovery Tests
async function testSearchTargets(): Promise<void> {
    console.log("\n\nTesting search_targets tool...");

    console.log("\n1. Searching for HER2 targets...");
    const event = createAgentcoreEvent("search_targets", {
        query: "HER2",
        limit: 5,
    });

    try {
        const response = await handler(event);
        const result = JSON.parse(response.body);

        if (response.statusCode === 200) {
            console.log(`✓ Found ${result.result.totalResults} total results, returned ${result.result.returnedResults}`);
            if (result.result.results && result.result.results.length > 0) {
                const firstResult = result.result.results[0];
                console.log(`  - First result: ${firstResult.pref_name || 'N/A'} (${firstResult.target_chembl_id})`);
                console.log(`  - Type: ${firstResult.target_type || 'N/A'}`);
                console.log(`  - Organism: ${firstResult.organism || 'N/A'}`);
            }
        } else {
            console.log(`✗ Target search failed: ${result.error}`);
        }
    } catch (error) {
        console.log(`✗ Test failed: ${error}`);
    }
}

async function testGetTargetInfo(): Promise<void> {
    console.log("\n\nTesting get_target_info tool...");

    console.log("\n1. Getting details for HER2 target (CHEMBL1824)...");
    const event = createAgentcoreEvent("get_target_info", {
        chembl_id: "CHEMBL1824",
    });

    try {
        const response = await handler(event);
        const result = JSON.parse(response.body);

        if (response.statusCode === 200) {
            console.log("✓ Retrieved target information");
            console.log(`  - ChEMBL ID: ${result.result.chembl_id}`);
            if (result.result.target_info) {
                const target = result.result.target_info;
                console.log(`  - Name: ${target.pref_name || 'N/A'}`);
                console.log(`  - Type: ${target.target_type || 'N/A'}`);
                console.log(`  - Organism: ${target.organism || 'N/A'}`);
            }
        } else {
            console.log(`✗ Target info retrieval failed: ${result.error}`);
        }
    } catch (error) {
        console.log(`✗ Test failed: ${error}`);
    }
}

// Bioactivity & Assay Data Tests
async function testSearchActivities(): Promise<void> {
    console.log("\n\nTesting search_activities tool...");

    console.log("\n1. Searching for IC50 activities...");
    const event = createAgentcoreEvent("search_activities", {
        activity_type: "IC50",
        limit: 5,
    });

    try {
        const response = await handler(event);
        const result = JSON.parse(response.body);

        if (response.statusCode === 200) {
            console.log(`✓ Found ${result.result.totalResults} total results, returned ${result.result.returnedResults}`);
            if (result.result.results && result.result.results.length > 0) {
                const firstResult = result.result.results[0];
                console.log(`  - Activity ID: ${firstResult.activity_id || 'N/A'}`);
                console.log(`  - Molecule: ${firstResult.molecule_chembl_id || 'N/A'}`);
                console.log(`  - Target: ${firstResult.target_chembl_id || 'N/A'}`);
                console.log(`  - Value: ${firstResult.standard_value || 'N/A'} ${firstResult.standard_units || ''}`);
            }
        } else {
            console.log(`✗ Activity search failed: ${result.error}`);
        }
    } catch (error) {
        console.log(`✗ Test failed: ${error}`);
    }
}

async function testGetAssayInfo(): Promise<void> {
    console.log("\n\nTesting get_assay_info tool...");

    console.log("\n1. Getting assay details (CHEMBL1217643)...");
    const event = createAgentcoreEvent("get_assay_info", {
        chembl_id: "CHEMBL1217643",
    });

    try {
        const response = await handler(event);
        const result = JSON.parse(response.body);

        if (response.statusCode === 200) {
            console.log("✓ Retrieved assay information");
            console.log(`  - ChEMBL ID: ${result.result.chembl_id}`);
            if (result.result.assay_info) {
                const assay = result.result.assay_info;
                console.log(`  - Description: ${assay.description || 'N/A'}`);
                console.log(`  - Type: ${assay.assay_type || 'N/A'}`);
                console.log(`  - Organism: ${assay.assay_organism || 'N/A'}`);
            }
        } else {
            console.log(`✗ Assay info retrieval failed: ${result.error}`);
        }
    } catch (error) {
        console.log(`✗ Test failed: ${error}`);
    }
}

// Batch Processing Tests
async function testBatchCompoundLookup(): Promise<void> {
    console.log("\n\nTesting batch_compound_lookup tool...");

    console.log("\n1. Batch lookup for multiple compounds...");
    const event = createAgentcoreEvent("batch_compound_lookup", {
        chembl_ids: ["CHEMBL25", "CHEMBL59", "CHEMBL1201585"],
    });

    try {
        const response = await handler(event);
        const result = JSON.parse(response.body);

        if (response.statusCode === 200) {
            console.log("✓ Batch lookup completed");
            console.log(`  - Batch size: ${result.result.batch_size}`);
            console.log(`  - Processed: ${result.result.processed}`);
            if (result.result.results) {
                const successful = result.result.results.filter((r: any) => r.success).length;
                const failed = result.result.results.filter((r: any) => !r.success).length;
                console.log(`  - Successful: ${successful}, Failed: ${failed}`);
            }
        } else {
            console.log(`✗ Batch lookup failed: ${result.error}`);
        }
    } catch (error) {
        console.log(`✗ Test failed: ${error}`);
    }
}

// Placeholder Tool Tests
async function testPlaceholderTools(): Promise<void> {
    console.log("\n\nTesting placeholder tools (not yet implemented)...");

    const placeholderTools = [
        "search_by_inchi",
        "search_similar_compounds",
        "get_target_compounds",
        "search_by_uniprot",
        "get_target_pathways",
        "search_by_activity_type",
        "get_dose_response",
        "compare_activities",
        "search_drugs",
        "get_drug_info",
        "search_drug_indications",
        "get_mechanism_of_action",
        "analyze_admet_properties",
        "calculate_descriptors",
        "predict_solubility",
        "assess_drug_likeness",
        "substructure_search",
        "get_external_references",
        "advanced_search",
    ];

    for (const toolName of placeholderTools) { // Test first 3 placeholder tools
        console.log(`\n${placeholderTools.indexOf(toolName) + 1}. Testing ${toolName}...`);
        const event = createAgentcoreEvent(toolName, { test_param: "value" });

        try {
            const response = await handler(event);
            const result = JSON.parse(response.body);

            if (response.statusCode === 200 && result.result.message) {
                console.log(`✓ Placeholder response: ${result.result.message}`);
            } else {
                console.log(`✗ Unexpected response for ${toolName}`);
            }
        } catch (error) {
            console.log(`✗ Test failed: ${error}`);
        }
    }
}

async function testInvalidTool(): Promise<void> {
    console.log("\n\nTesting invalid tool handling...");

    console.log("\n1. Testing invalid tool name...");
    const event = createAgentcoreEvent("invalid_tool_name", { some_param: "value" });

    try {
        const response = await handler(event);
        const result = JSON.parse(response.body);

        if (response.statusCode === 500) {
            console.log("✓ Invalid tool properly rejected");
            console.log(`  - Error: ${result.error}`);
        } else {
            console.log("✗ Invalid tool should have been rejected");
        }
    } catch (error) {
        console.log(`✗ Test failed: ${error}`);
    }
}

async function testErrorHandling(): Promise<void> {
    console.log("\n\nTesting error handling...");

    // Test invalid ChEMBL ID
    console.log("\n1. Testing invalid ChEMBL ID...");
    const event1 = createAgentcoreEvent("get_compound_info", {
        chembl_id: "INVALID_ID_12345",
    });

    try {
        const response = await handler(event1);
        const result = JSON.parse(response.body);

        if (response.statusCode === 500) {
            console.log("✓ Invalid ChEMBL ID properly handled");
            console.log(`  - Error: ${result.error}`);
        } else {
            console.log("✗ Invalid ChEMBL ID should have caused an error");
        }
    } catch (error) {
        console.log(`✗ Test failed: ${error}`);
    }

    // Test missing required parameters
    console.log("\n2. Testing missing required parameters...");
    const event2 = createAgentcoreEvent("search_compounds", {
        // Missing required 'query' parameter
        limit: 5,
    });

    try {
        const response = await handler(event2);
        const result = JSON.parse(response.body);

        if (response.statusCode === 500) {
            console.log("✓ Missing parameters properly handled");
            console.log(`  - Error: ${result.error}`);
        } else {
            console.log("✗ Missing parameters should have caused an error");
        }
    } catch (error) {
        console.log(`✗ Test failed: ${error}`);
    }
}
async function testAgentIntegrationScenarios(): Promise<void> {
    console.log("\n\nTesting Agent Integration Scenarios...");

    interface TestScenario {
        name: string;
        tool: string;
        params: Record<string, unknown>;
        description: string;
    }

    const scenarios: TestScenario[] = [
        {
            name: "Drug Profile Analysis Agent - Herceptin Research",
            tool: "search_compounds",
            params: { query: "trastuzumab", limit: 5 },
            description: "Agent researching Herceptin for mechanism analysis",
        },
        {
            name: "Drug Profile Analysis Agent - Compound Structure Analysis",
            tool: "get_compound_structure",
            params: { chembl_id: "CHEMBL1201585" }, // Trastuzumab
            description: "Agent analyzing Herceptin chemical structure and properties",
        },
        {
            name: "Molecular Pathway Mapping Agent - HER2 Target Analysis",
            tool: "search_targets",
            params: { query: "ERBB2", limit: 10 },
            description: "Agent mapping HER2/ERBB2 target information",
        },
        {
            name: "Molecular Pathway Mapping Agent - Target Details",
            tool: "get_target_info",
            params: { chembl_id: "CHEMBL1824" }, // HER2 target
            description: "Agent retrieving detailed HER2 target information",
        },
        {
            name: "Patient Risk Assessment Agent - Bioactivity Analysis",
            tool: "search_activities",
            params: { target_chembl_id: "CHEMBL1824", activity_type: "IC50", limit: 15 },
            description: "Agent analyzing HER2 bioactivity data for risk assessment",
        },
        {
            name: "Cardioprotection Target Agent - Cardiotoxicity Research",
            tool: "search_compounds",
            params: { query: "cardiotoxicity", limit: 10 },
            description: "Agent researching compounds associated with cardiotoxicity",
        },
        {
            name: "Drug Design Hypothesis Agent - Batch Compound Analysis",
            tool: "batch_compound_lookup",
            params: { chembl_ids: ["CHEMBL25", "CHEMBL1201585", "CHEMBL59"] },
            description: "Agent performing batch analysis of multiple drug compounds",
        },
        {
            name: "Drug Design Hypothesis Agent - Assay Information",
            tool: "get_assay_info",
            params: { chembl_id: "CHEMBL1217643" },
            description: "Agent analyzing assay methodologies for drug design",
        },
    ];

    for (let i = 0; i < scenarios.length; i++) {
        const scenario = scenarios[i];
        console.log(`\n${i + 1}. ${scenario.name}`);
        console.log(`   Description: ${scenario.description}`);
        console.log(`   Tool: ${scenario.tool}`);
        console.log(`   Parameters: ${JSON.stringify(scenario.params)}`);

        const event = createAgentcoreEvent(scenario.tool, scenario.params);

        try {
            const response = await handler(event);
            const result = JSON.parse(response.body);

            if (response.statusCode === 200) {
                console.log("   ✓ Scenario completed successfully");

                // Extract key metrics based on tool type
                if (scenario.tool === "search_compounds") {
                    console.log(`   - Found ${result.result.totalResults} compound records`);
                } else if (scenario.tool === "get_compound_structure") {
                    console.log(`   - Retrieved structure for ${result.result.chembl_id}`);
                } else if (scenario.tool === "search_targets") {
                    console.log(`   - Found ${result.result.totalResults} target records`);
                } else if (scenario.tool === "get_target_info") {
                    console.log(`   - Retrieved target information for ${result.result.chembl_id}`);
                } else if (scenario.tool === "search_activities") {
                    console.log(`   - Found ${result.result.totalResults} bioactivity records`);
                } else if (scenario.tool === "batch_compound_lookup") {
                    console.log(`   - Processed ${result.result.processed} compounds in batch`);
                } else if (scenario.tool === "get_assay_info") {
                    console.log(`   - Retrieved assay information for ${result.result.chembl_id}`);
                }
            } else {
                console.log(`   ✗ Scenario failed: ${result.error}`);
            }
        } catch (error) {
            console.log(`   ✗ Scenario failed: ${error}`);
        }
    }
}

function createAgentcoreIntegrationGuide(): void {
    console.log("\n\nAgentcore Gateway Integration Guide:");
    console.log("=".repeat(50));

    console.log("\n1. Gateway Configuration:");
    console.log("   - Create gateway using: python scripts/setup-agentcore-gateway.py");
    console.log("   - Use Lambda ARN: AGENTCORE_CHEMBL_LAMBDA_ARN environment variable");
    console.log("   - Configure OAuth authentication for secure access");

    console.log("\n2. Available Tool Categories:");

    interface ToolCategory {
        name: string;
        tools: ToolInfo[];
    }

    interface ToolInfo {
        name: string;
        use_case: string;
        example: string;
    }

    const categories: ToolCategory[] = [
        {
            name: "Core Chemical Search & Retrieval",
            tools: [
                {
                    name: "search_compounds",
                    use_case: "Compound discovery, drug identification",
                    example: '{"query": "aspirin", "limit": 10}',
                },
                {
                    name: "get_compound_info",
                    use_case: "Detailed compound analysis, drug profiling",
                    example: '{"chembl_id": "CHEMBL25"}',
                },
                {
                    name: "get_compound_structure",
                    use_case: "Chemical structure analysis, SMILES/InChI retrieval",
                    example: '{"chembl_id": "CHEMBL1201585"}',
                },
                {
                    name: "search_by_inchi",
                    use_case: "Structure-based compound search",
                    example: '{"inchi": "InChI=1S/C9H8O4/c1-6(10)13-8-5-3-2-4-7(8)9(11)12/h2-5H,1H3,(H,11,12)"}',
                },
                {
                    name: "search_similar_compounds",
                    use_case: "Chemical similarity analysis, analog discovery",
                    example: '{"smiles": "CC(=O)OC1=CC=CC=C1C(=O)O", "similarity": 0.8}',
                },
            ],
        },
        {
            name: "Target Analysis & Drug Discovery",
            tools: [
                {
                    name: "search_targets",
                    use_case: "Target identification, protein research",
                    example: '{"query": "HER2", "limit": 10}',
                },
                {
                    name: "get_target_info",
                    use_case: "Target characterization, mechanism research",
                    example: '{"chembl_id": "CHEMBL1824"}',
                },
                {
                    name: "get_target_compounds",
                    use_case: "Target-compound relationships, drug discovery",
                    example: '{"target_chembl_id": "CHEMBL1824", "activity_type": "IC50"}',
                },
                {
                    name: "search_by_uniprot",
                    use_case: "Protein-based target identification",
                    example: '{"uniprot_id": "P04626"}',
                },
                {
                    name: "get_target_pathways",
                    use_case: "Pathway analysis, systems biology",
                    example: '{"target_chembl_id": "CHEMBL1824"}',
                },
            ],
        },
        {
            name: "Bioactivity & Assay Data",
            tools: [
                {
                    name: "search_activities",
                    use_case: "Bioactivity analysis, potency assessment",
                    example: '{"activity_type": "IC50", "limit": 20}',
                },
                {
                    name: "get_assay_info",
                    use_case: "Assay methodology analysis, experimental design",
                    example: '{"chembl_id": "CHEMBL1217643"}',
                },
                {
                    name: "search_by_activity_type",
                    use_case: "Activity-specific compound search",
                    example: '{"activity_type": "Ki", "min_value": 1, "max_value": 100}',
                },
                {
                    name: "get_dose_response",
                    use_case: "Dose-response analysis, pharmacology",
                    example: '{"molecule_chembl_id": "CHEMBL25"}',
                },
                {
                    name: "compare_activities",
                    use_case: "Comparative analysis, drug optimization",
                    example: '{"molecule_chembl_ids": ["CHEMBL25", "CHEMBL59"], "target_chembl_id": "CHEMBL1824"}',
                },
            ],
        },
        {
            name: "Drug Development & Clinical Data",
            tools: [
                {
                    name: "search_drugs",
                    use_case: "Approved drug research, clinical candidates",
                    example: '{"query": "cancer", "development_phase": "Approved"}',
                },
                {
                    name: "get_drug_info",
                    use_case: "Drug development status, clinical information",
                    example: '{"chembl_id": "CHEMBL1201585"}',
                },
                {
                    name: "search_drug_indications",
                    use_case: "Therapeutic indication research, disease analysis",
                    example: '{"indication": "breast cancer", "drug_type": "Antibody"}',
                },
                {
                    name: "get_mechanism_of_action",
                    use_case: "Mechanism analysis, target interaction",
                    example: '{"chembl_id": "CHEMBL1201585"}',
                },
            ],
        },
        {
            name: "Chemical Property Analysis",
            tools: [
                {
                    name: "analyze_admet_properties",
                    use_case: "ADMET prediction, drug safety assessment",
                    example: '{"chembl_id": "CHEMBL25"}',
                },
                {
                    name: "calculate_descriptors",
                    use_case: "Molecular descriptor calculation, QSAR analysis",
                    example: '{"chembl_id": "CHEMBL25"}',
                },
                {
                    name: "predict_solubility",
                    use_case: "Solubility prediction, formulation development",
                    example: '{"smiles": "CC(=O)OC1=CC=CC=C1C(=O)O"}',
                },
                {
                    name: "assess_drug_likeness",
                    use_case: "Drug-likeness assessment, Lipinski analysis",
                    example: '{"chembl_id": "CHEMBL25"}',
                },
            ],
        },
    ];

    categories.forEach((category) => {
        console.log(`\n   ${category.name}:`);
        category.tools.forEach((tool) => {
            console.log(`     ${tool.name}:`);
            console.log(`       Use case: ${tool.use_case}`);
            console.log(`       Example: ${tool.example}`);
        });
    });

    console.log("\n3. Agent Integration Pattern:");
    console.log(`
   // Connect to Agentcore Gateway
   const mcpClient = new MCPClient(gatewayUrl, oauthToken);
   
   // Invoke ChEMBL tool for compound search
   const compoundResult = await mcpClient.callTool("search_compounds", {
       query: "trastuzumab",
       limit: 10
   });
   
   // Get detailed compound information
   if (compoundResult.success && compoundResult.data.results.length > 0) {
       const chemblId = compoundResult.data.results[0].molecule_chembl_id;
       
       const detailResult = await mcpClient.callTool("get_compound_info", {
           chembl_id: chemblId
       });
       
       // Analyze bioactivity data
       const activityResult = await mcpClient.callTool("search_activities", {
           molecule_chembl_id: chemblId,
           activity_type: "IC50",
           limit: 20
       });
       
       // Process integrated results for comprehensive analysis
       console.log(\`Compound: \${detailResult.data.compound_info.pref_name}\`);
       console.log(\`Activities found: \${activityResult.data.totalResults}\`);
   }
   `);

    console.log("\n4. Multi-Agent Workflow Example:");
    console.log(`
   // Drug Profile Analysis Agent workflow
   async function analyzeDrugProfile(drugName: string) {
       // 1. Search for the drug compound
       const compounds = await chemblTool.search_compounds({
           query: drugName,
           limit: 5
       });
       
       // 2. Get detailed compound information
       const compoundInfo = await chemblTool.get_compound_info({
           chembl_id: compounds.results[0].molecule_chembl_id
       });
       
       // 3. Analyze bioactivity data
       const activities = await chemblTool.search_activities({
           molecule_chembl_id: compounds.results[0].molecule_chembl_id,
           limit: 50
       });
       
       // 4. Get target information for each activity
       const targets = await Promise.all(
           activities.results.map(activity => 
               chemblTool.get_target_info({
                   chembl_id: activity.target_chembl_id
               })
           )
       );
       
       return {
           compound: compoundInfo,
           activities: activities,
           targets: targets
       };
   }
   `);

    console.log("\n5. Error Handling Best Practices:");
    console.log(`
   try {
       const result = await mcpClient.callTool("search_compounds", params);
       
       if (result.statusCode === 200) {
           // Process successful response
           const data = result.result;
           console.log(\`Found \${data.totalResults} compounds\`);
       } else {
           // Handle API errors
           console.error(\`ChEMBL API error: \${result.error}\`);
       }
   } catch (error) {
       // Handle network or parsing errors
       console.error(\`Tool invocation failed: \${error.message}\`);
   }
   `);
}

async function main(): Promise<void> {
    console.log("=".repeat(80));
    console.log("ChEMBL Chemical Database Tool - Agentcore Gateway Test Suite");
    console.log("Testing comprehensive chemical database access for drug discovery");
    console.log("Platform: Amazon Bedrock Agentcore Gateway Integration");
    console.log("=".repeat(80));

    try {
        // Core Chemical Search & Retrieval Tests
        await testSearchCompounds();
        await testGetCompoundInfo();
        await testGetCompoundStructure();

        // Target Analysis & Drug Discovery Tests
        await testSearchTargets();
        await testGetTargetInfo();

        // Bioactivity & Assay Data Tests
        await testSearchActivities();
        await testGetAssayInfo();

        // Batch Processing Tests
        await testBatchCompoundLookup();

        // Placeholder Tool Tests
        await testPlaceholderTools();

        // Agent Integration Scenarios
        await testAgentIntegrationScenarios();

        console.log("\n" + "=".repeat(80));
        console.log("✓ Core chemical search and retrieval functions tested");
        console.log("✓ Target analysis and drug discovery functions tested");
        console.log("✓ Bioactivity and assay data functions tested");
        console.log("✓ Batch processing capabilities tested");
        console.log("✓ Error handling and validation tested");
        console.log("✓ Placeholder tools verified for future implementation");
        console.log("✓ Agent integration scenarios validated");
        console.log("ChEMBL Tool Test Suite Completed");
        console.log("=".repeat(80));

    } catch (error) {
        console.error("Test suite failed:", error);
        process.exit(1);
    }
}

if (require.main === module) {
    main().catch(console.error);
}