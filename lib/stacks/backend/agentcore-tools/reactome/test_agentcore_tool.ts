#!/usr/bin/env ts-node
/**
 * Test script for Reactome Pathway Analysis Tool - Agentcore Gateway Version
 *
 * This script tests the Reactome tool functionality as it would be invoked by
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

async function testSearchPathways(): Promise<void> {
    console.log("Testing search_pathways tool...");

    // Test 1: Search for apoptosis pathways
    console.log("\n1. Searching for apoptosis pathways...");
    const event1 = createAgentcoreEvent("search_pathways", {
        query: "apoptosis",
        type: "pathway",
        size: 5,
    });

    try {
        const response = await handler(event1);
        const result = JSON.parse(response.body);

        if (result.success) {
            console.log(
                `✓ Found ${result.data.totalResults} total results, returned ${result.data.returnedResults}`
            );
            if (result.data.results && result.data.results.length > 0) {
                const firstResult = result.data.results[0];
                console.log(`  - First result: ${firstResult.name} (${firstResult.id})`);
                console.log(`  - Type: ${firstResult.type}`);
                console.log(`  - Species: ${firstResult.species}`);
            }
        } else {
            console.log(`✗ Search failed: ${result.error}`);
        }
    } catch (error) {
        console.log(`✗ Test failed: ${error}`);
    }

    // Test 2: Search for HER2 signaling
    console.log("\n2. Searching for HER2 signaling pathways...");
    const event2 = createAgentcoreEvent("search_pathways", {
        query: "HER2 signaling",
        size: 3,
    });

    try {
        const response = await handler(event2);
        const result = JSON.parse(response.body);

        if (result.success) {
            console.log(`✓ Found ${result.data.totalResults} total results`);
        } else {
            console.log(`✗ Search failed: ${result.error}`);
        }
    } catch (error) {
        console.log(`✗ Test failed: ${error}`);
    }
}

async function testGetPathwayDetails(): Promise<void> {
    console.log("\n\nTesting get_pathway_details tool...");

    console.log("\n1. Getting details for apoptosis pathway...");
    const event = createAgentcoreEvent("get_pathway_details", {
        id: "apoptosis",
    });

    try {
        const response = await handler(event);
        const result = JSON.parse(response.body);

        if (result.success) {
            console.log("✓ Retrieved pathway details");
            console.log(`  - Pathway ID: ${result.data.id}`);
            console.log(`  - Original Query: ${result.data.originalQuery}`);
            if (result.data.basicInfo) {
                console.log(
                    `  - Name: ${result.data.basicInfo.displayName || result.data.basicInfo.name}`
                );
                console.log(`  - Type: ${result.data.basicInfo.schemaClass}`);
            }
            console.log(`  - URL: ${result.data.url}`);
        } else {
            console.log(`✗ Details retrieval failed: ${result.error}`);
        }
    } catch (error) {
        console.log(`✗ Test failed: ${error}`);
    }
}

async function testFindPathwaysByGene(): Promise<void> {
    console.log("\n\nTesting find_pathways_by_gene tool...");

    console.log("\n1. Finding pathways for ERBB2 gene...");
    const event = createAgentcoreEvent("find_pathways_by_gene", {
        gene: "ERBB2",
        species: "Homo sapiens",
    });

    try {
        const response = await handler(event);
        const result = JSON.parse(response.body);

        if (result.success) {
            console.log(`✓ Found ${result.data.pathwayCount} pathways for ${result.data.gene}`);
            if (result.data.protein) {
                console.log(`  - Protein: ${result.data.protein.name} (${result.data.protein.id})`);
                console.log(`  - Species: ${result.data.protein.species}`);
            }
            if (result.data.pathways && result.data.pathways.length > 0) {
                console.log("  - Sample pathways:");
                result.data.pathways
                    .slice(0, 3)
                    .forEach((pathway: { name: string; id: string }) => {
                        console.log(`    * ${pathway.name} (${pathway.id})`);
                    });
            }
        } else {
            console.log(`✗ Gene pathway search failed: ${result.error}`);
        }
    } catch (error) {
        console.log(`✗ Test failed: ${error}`);
    }
}

async function testFindPathwaysByDisease(): Promise<void> {
    console.log("\n\nTesting find_pathways_by_disease tool...");

    console.log("\n1. Finding pathways for cancer...");
    const event = createAgentcoreEvent("find_pathways_by_disease", {
        disease: "cancer",
        size: 10,
    });

    try {
        const response = await handler(event);
        const result = JSON.parse(response.body);

        if (result.success) {
            console.log(`✓ Found ${result.data.pathwayCount} cancer-related pathways`);
            if (result.data.pathways && result.data.pathways.length > 0) {
                console.log("  - Sample pathways:");
                result.data.pathways
                    .slice(0, 3)
                    .forEach((pathway: { name: string; id: string }) => {
                        console.log(`    * ${pathway.name} (${pathway.id})`);
                    });
            }
        } else {
            console.log(`✗ Disease pathway search failed: ${result.error}`);
        }
    } catch (error) {
        console.log(`✗ Test failed: ${error}`);
    }
}

async function testGetPathwayHierarchy(): Promise<void> {
    console.log("\n\nTesting get_pathway_hierarchy tool...");

    console.log("\n1. Getting hierarchy for apoptosis pathway...");
    const event = createAgentcoreEvent("get_pathway_hierarchy", {
        id: "apoptosis",
    });

    try {
        const response = await handler(event);
        const result = JSON.parse(response.body);

        if (result.success) {
            console.log("✓ Retrieved pathway hierarchy");
            console.log(`  - Pathway: ${result.data.basicInfo?.name}`);
            console.log(`  - Type: ${result.data.basicInfo?.type}`);
            console.log(`  - Species: ${result.data.basicInfo?.species}`);
            if (Array.isArray(result.data.children) && result.data.children.length > 0) {
                console.log(`  - Child events: ${result.data.children.length}`);
            }
        } else {
            console.log(`✗ Hierarchy retrieval failed: ${result.error}`);
        }
    } catch (error) {
        console.log(`✗ Test failed: ${error}`);
    }
}

async function testGetPathwayParticipants(): Promise<void> {
    console.log("\n\nTesting get_pathway_participants tool...");

    console.log("\n1. Getting participants for apoptosis pathway...");
    const event = createAgentcoreEvent("get_pathway_participants", {
        id: "apoptosis",
    });

    try {
        const response = await handler(event);
        const result = JSON.parse(response.body);

        if (result.success) {
            console.log("✓ Retrieved pathway participants");
            console.log(`  - Participant count: ${result.data.participantCount}`);
            if (result.data.participants && Array.isArray(result.data.participants)) {
                console.log("  - Sample participants:");
                result.data.participants
                    .slice(0, 3)
                    .forEach((participant: { name: string; type: string }) => {
                        console.log(`    * ${participant.name} (${participant.type})`);
                    });
            }
        } else {
            console.log(`✗ Participants retrieval failed: ${result.error}`);
        }
    } catch (error) {
        console.log(`✗ Test failed: ${error}`);
    }
}

async function testGetPathwayReactions(): Promise<void> {
    console.log("\n\nTesting get_pathway_reactions tool...");

    console.log("\n1. Getting reactions for apoptosis pathway...");
    const event = createAgentcoreEvent("get_pathway_reactions", {
        id: "apoptosis",
    });

    try {
        const response = await handler(event);
        const result = JSON.parse(response.body);

        if (result.success) {
            console.log("✓ Retrieved pathway reactions");
            console.log(`  - Reaction count: ${result.data.reactionCount}`);
            if (result.data.reactions && result.data.reactions.length > 0) {
                console.log("  - Sample reactions:");
                result.data.reactions
                    .slice(0, 3)
                    .forEach((reaction: { name: string; type: string }) => {
                        console.log(`    * ${reaction.name} (${reaction.type})`);
                    });
            }
        } else {
            console.log(`✗ Reactions retrieval failed: ${result.error}`);
        }
    } catch (error) {
        console.log(`✗ Test failed: ${error}`);
    }
}

async function testGetProteinInteractions(): Promise<void> {
    console.log("\n\nTesting get_protein_interactions tool...");

    console.log("\n1. Getting protein interactions for apoptosis pathway...");
    const event = createAgentcoreEvent("get_protein_interactions", {
        pathwayId: "apoptosis",
        interactionType: "all",
    });

    try {
        const response = await handler(event);
        const result = JSON.parse(response.body);

        if (result.success) {
            console.log("✓ Retrieved protein interactions");
            console.log(`  - Interaction count: ${result.data.interactionCount}`);
            console.log(`  - Interaction type: ${result.data.interactionType}`);
            if (result.data.interactions && result.data.interactions.length > 0) {
                console.log("  - Sample interactions:");
                result.data.interactions
                    .slice(0, 3)
                    .forEach((interaction: { name: string; type: string }) => {
                        console.log(`    * ${interaction.name} (${interaction.type})`);
                    });
            }
        } else {
            console.log(`✗ Interactions retrieval failed: ${result.error}`);
        }
    } catch (error) {
        console.log(`✗ Test failed: ${error}`);
    }
}

async function testInvalidTool(): Promise<void> {
    console.log("\n\nTesting invalid tool handling...");

    console.log("\n1. Testing invalid tool name...");
    const event = createAgentcoreEvent("invalid_tool_name", { some_param: "value" });

    try {
        const response = await handler(event);
        const result = JSON.parse(response.body);

        if (!result.success) {
            console.log("✓ Invalid tool properly rejected");
            console.log(`  - Error: ${result.error}`);
        } else {
            console.log("✗ Invalid tool should have been rejected");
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
            name: "Drug Profile Analysis Agent - HER2 Pathway Research",
            tool: "search_pathways",
            params: { query: "HER2 signaling", type: "pathway", size: 5 },
            description: "Agent researching HER2 pathways for cardiotoxicity analysis",
        },
        {
            name: "Molecular Pathway Mapping Agent - ERBB2 Analysis",
            tool: "find_pathways_by_gene",
            params: { gene: "ERBB2", species: "Homo sapiens" },
            description: "Agent mapping ERBB2 protein pathway associations",
        },
        {
            name: "Cardioprotection Target Agent - Heart Failure Pathways",
            tool: "find_pathways_by_disease",
            params: { disease: "heart failure", size: 15 },
            description: "Agent identifying heart failure-associated pathways",
        },
        {
            name: "Patient Risk Assessment Agent - Apoptosis Mechanisms",
            tool: "get_pathway_details",
            params: { id: "apoptosis" },
            description: "Agent analyzing apoptosis pathway details for risk assessment",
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

            if (result.success) {
                console.log("   ✓ Scenario completed successfully");

                // Extract key metrics based on tool type
                if (scenario.tool === "search_pathways") {
                    console.log(`   - Found ${result.data.totalResults} pathway records`);
                } else if (scenario.tool === "find_pathways_by_gene") {
                    console.log(
                        `   - Identified ${result.data.pathwayCount} gene-associated pathways`
                    );
                } else if (scenario.tool === "find_pathways_by_disease") {
                    console.log(
                        `   - Found ${result.data.pathwayCount} disease-associated pathways`
                    );
                } else if (scenario.tool === "get_pathway_details") {
                    console.log(
                        `   - Retrieved detailed pathway information for ${result.data.id}`
                    );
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
    console.log("   - Use MCP endpoint for agent connections");
    console.log("   - Configure OAuth authentication");

    console.log("\n2. Available Tools:");
    interface ToolInfo {
        name: string;
        use_case: string;
        example: string;
    }

    const tools: ToolInfo[] = [
        {
            name: "search_pathways",
            use_case: "Pathway discovery, systems biology analysis",
            example: '{"query": "apoptosis", "type": "pathway", "size": 10}',
        },
        {
            name: "get_pathway_details",
            use_case: "Detailed pathway analysis, mechanism research",
            example: '{"id": "R-HSA-109581"}',
        },
        {
            name: "find_pathways_by_gene",
            use_case: "Gene function analysis, target identification",
            example: '{"gene": "ERBB2", "species": "Homo sapiens"}',
        },
        {
            name: "find_pathways_by_disease",
            use_case: "Disease mechanism research, therapeutic targets",
            example: '{"disease": "cancer", "size": 20}',
        },
        {
            name: "get_pathway_hierarchy",
            use_case: "Pathway organization, regulatory relationships",
            example: '{"id": "R-HSA-1640170"}',
        },
        {
            name: "get_pathway_participants",
            use_case: "Molecular component analysis, drug targets",
            example: '{"id": "R-HSA-1640170"}',
        },
        {
            name: "get_pathway_reactions",
            use_case: "Biochemical mechanism analysis, intervention points",
            example: '{"id": "R-HSA-1640170"}',
        },
        {
            name: "get_protein_interactions",
            use_case: "Network analysis, protein interaction mapping",
            example: '{"pathwayId": "R-HSA-1640170", "interactionType": "all"}',
        },
    ];

    tools.forEach((tool) => {
        console.log(`\n   ${tool.name}:`);
        console.log(`     Use case: ${tool.use_case}`);
        console.log(`     Example: ${tool.example}`);
    });

    console.log("\n3. Agent Integration Pattern:");
    console.log(`
   // Connect to Agentcore Gateway
   const mcpClient = new MCPClient(gatewayUrl, oauthToken);
   
   // Invoke Reactome tool
   const result = await mcpClient.callTool("search_pathways", {
       query: "HER2 signaling",
       type: "pathway",
       size: 10
   });
   
   // Process results
   if (result.success) {
       const pathways = result.data.results;
       for (const pathway of pathways) {
           // Use structured pathway data for analysis
           console.log(\`Found pathway: \${pathway.name} (\${pathway.id})\`);
       }
   }
   `);
}

async function main(): Promise<void> {
    console.log("Reactome Pathway Analysis Tool - Agentcore Gateway Testing");
    console.log("=".repeat(70));

    // Test individual tools
    await testSearchPathways();
    await testGetPathwayDetails();
    await testFindPathwaysByGene();
    await testFindPathwaysByDisease();
    await testGetPathwayHierarchy();
    await testGetPathwayParticipants();
    await testGetPathwayReactions();
    await testGetProteinInteractions();
    await testInvalidTool();

    // Test agent integration scenarios
    await testAgentIntegrationScenarios();

    // Show integration guide
    createAgentcoreIntegrationGuide();

    console.log("\n" + "=".repeat(70));
    console.log("Testing completed!");
}

if (require.main === module) {
    main().catch(console.error);
}
