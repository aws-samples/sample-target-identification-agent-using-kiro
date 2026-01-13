#!/usr/bin/env node
/**
 * ChEMBL AgentCore Tool
 * AgentCore Lambda handler for ChEMBL chemical database access
 *
 * Copyright (c) 2025 Target Identification Platform
 * Licensed under Apache License Version 2.0
 * 
 * Adapted from Augmented-Nature MCP 
 * https://github.com/Augmented-Nature/ChEMBL-MCP-Server
 *
 * This handler provides comprehensive access to ChEMBL's chemical database
 * through Amazon Bedrock AgentCore Gateway, enabling AI systems to perform
 * drug discovery and chemical analysis.
 */

import axios, { AxiosInstance } from "axios";

// AgentCore event and response types
interface AgentCoreEvent {
    tool_name: string;
    parameters: Record<string, unknown>;
    request_id: string;
    agent_id: string;
    gateway_id: string;
}

interface AgentCoreResponse {
    statusCode: number;
    body: string;
}

// ChEMBL API response types (for documentation purposes)
// These interfaces define the expected structure of ChEMBL API responses
// but are not used directly in the implementation to maintain flexibility

// Tool parameter types
interface SearchArgs {
    query: string;
    limit?: number;
    offset?: number;
}

interface ChemblIdArgs {
    chembl_id: string;
}



interface ActivitySearchArgs {
    target_chembl_id?: string;
    assay_chembl_id?: string;
    molecule_chembl_id?: string;
    activity_type?: string;
    limit?: number;
}

interface BatchArgs {
    chembl_ids: string[];
}

// Type guards and validation functions
const isValidSearchArgs = (args: unknown): args is SearchArgs => {
    return (
        typeof args === "object" &&
        args !== null &&
        typeof (args as SearchArgs).query === "string" &&
        (args as SearchArgs).query.length > 0 &&
        ((args as SearchArgs).limit === undefined ||
            (typeof (args as SearchArgs).limit === "number" &&
                (args as SearchArgs).limit! > 0 &&
                (args as SearchArgs).limit! <= 1000)) &&
        ((args as SearchArgs).offset === undefined ||
            (typeof (args as SearchArgs).offset === "number" && (args as SearchArgs).offset! >= 0))
    );
};

const isValidChemblIdArgs = (args: unknown): args is ChemblIdArgs => {
    return (
        typeof args === "object" &&
        args !== null &&
        typeof (args as ChemblIdArgs).chembl_id === "string" &&
        (args as ChemblIdArgs).chembl_id.length > 0
    );
};



const isValidActivitySearchArgs = (args: unknown): args is ActivitySearchArgs => {
    return (
        typeof args === "object" &&
        args !== null &&
        ((args as ActivitySearchArgs).target_chembl_id === undefined ||
            typeof (args as ActivitySearchArgs).target_chembl_id === "string") &&
        ((args as ActivitySearchArgs).assay_chembl_id === undefined ||
            typeof (args as ActivitySearchArgs).assay_chembl_id === "string") &&
        ((args as ActivitySearchArgs).molecule_chembl_id === undefined ||
            typeof (args as ActivitySearchArgs).molecule_chembl_id === "string") &&
        ((args as ActivitySearchArgs).activity_type === undefined ||
            typeof (args as ActivitySearchArgs).activity_type === "string") &&
        ((args as ActivitySearchArgs).limit === undefined ||
            (typeof (args as ActivitySearchArgs).limit === "number" &&
                (args as ActivitySearchArgs).limit! > 0 &&
                (args as ActivitySearchArgs).limit! <= 1000)) &&
        ((args as ActivitySearchArgs).target_chembl_id !== undefined ||
            (args as ActivitySearchArgs).assay_chembl_id !== undefined ||
            (args as ActivitySearchArgs).molecule_chembl_id !== undefined)
    );
};

const isValidBatchArgs = (args: unknown): args is BatchArgs => {
    return (
        typeof args === "object" &&
        args !== null &&
        Array.isArray((args as BatchArgs).chembl_ids) &&
        (args as BatchArgs).chembl_ids.length > 0 &&
        (args as BatchArgs).chembl_ids.length <= 50 &&
        (args as BatchArgs).chembl_ids.every((id: unknown) => typeof id === "string" && (id as string).length > 0)
    );
};

class ChEMBLServer {
    private apiClient: AxiosInstance;

    constructor() {
        // Initialize ChEMBL API client
        this.apiClient = axios.create({
            baseURL: process.env.CHEMBL_API_BASE_URL || "https://www.ebi.ac.uk/chembl/api/data",
            timeout: parseInt(process.env.CHEMBL_API_TIMEOUT || "30000"),
            headers: {
                "User-Agent": process.env.CHEMBL_USER_AGENT || "ChEMBL-AgentCore-Tool/1.0.0",
                "Accept": "application/json",
            },
        });
    }

    // Core Chemical Search & Retrieval handlers
    async handleSearchCompounds(args: unknown) {
        if (!isValidSearchArgs(args)) {
            throw new Error("Invalid compound search arguments");
        }

        try {
            const response = await this.apiClient.get("/molecule/search.json", {
                params: {
                    q: args.query,
                    limit: args.limit || 25,
                    offset: args.offset || 0,
                },
            });

            return {
                query: args.query,
                totalResults: response.data.page_meta?.total_count || 0,
                returnedResults: response.data.molecules?.length || 0,
                results: response.data.molecules || [],
            };
        } catch (error) {
            throw new Error(
                `Error searching compounds: ${error instanceof Error ? error.message : "Unknown error"}`
            );
        }
    }

    async handleGetCompoundInfo(args: unknown) {
        if (!isValidChemblIdArgs(args)) {
            throw new Error("Invalid ChEMBL ID arguments");
        }

        try {
            const response = await this.apiClient.get(`/molecule/${args.chembl_id}.json`);
            return {
                chembl_id: args.chembl_id,
                compound_info: response.data,
            };
        } catch (error) {
            throw new Error(
                `Error getting compound info: ${error instanceof Error ? error.message : "Unknown error"}`
            );
        }
    }

    async handleGetCompoundStructure(args: unknown) {
        if (!isValidChemblIdArgs(args)) {
            throw new Error("Invalid ChEMBL ID arguments");
        }

        try {
            const response = await this.apiClient.get(`/molecule/${args.chembl_id}.json`);
            const compound = response.data;

            return {
                chembl_id: args.chembl_id,
                structures: compound.molecule_structures || {},
                properties: compound.molecule_properties || {},
            };
        } catch (error) {
            throw new Error(
                `Error getting compound structure: ${error instanceof Error ? error.message : "Unknown error"}`
            );
        }
    }

    // Target Analysis & Drug Discovery handlers
    async handleSearchTargets(args: unknown) {
        if (!isValidSearchArgs(args)) {
            throw new Error("Invalid target search arguments");
        }

        try {
            const response = await this.apiClient.get("/target/search.json", {
                params: {
                    q: args.query,
                    limit: args.limit || 25,
                },
            });

            return {
                query: args.query,
                totalResults: response.data.page_meta?.total_count || 0,
                returnedResults: response.data.targets?.length || 0,
                results: response.data.targets || [],
            };
        } catch (error) {
            throw new Error(
                `Error searching targets: ${error instanceof Error ? error.message : "Unknown error"}`
            );
        }
    }

    async handleGetTargetInfo(args: unknown) {
        if (!isValidChemblIdArgs(args)) {
            throw new Error("Invalid ChEMBL ID arguments");
        }

        try {
            const response = await this.apiClient.get(`/target/${args.chembl_id}.json`);
            return {
                chembl_id: args.chembl_id,
                target_info: response.data,
            };
        } catch (error) {
            throw new Error(
                `Error getting target info: ${error instanceof Error ? error.message : "Unknown error"}`
            );
        }
    }

    // Bioactivity & Assay Data handlers
    async handleSearchActivities(args: unknown) {
        if (!isValidActivitySearchArgs(args)) {
            throw new Error("Invalid activity search arguments");
        }

        try {
            const params: Record<string, unknown> = { limit: args.limit || 25 };
            if (args.target_chembl_id) params.target_chembl_id = args.target_chembl_id;
            if (args.molecule_chembl_id) params.molecule_chembl_id = args.molecule_chembl_id;
            if (args.activity_type) params.standard_type = args.activity_type;

            const response = await this.apiClient.get("/activity.json", { params });

            return {
                search_params: args,
                totalResults: response.data.page_meta?.total_count || 0,
                returnedResults: response.data.activities?.length || 0,
                results: response.data.activities || [],
            };
        } catch (error) {
            throw new Error(
                `Error searching activities: ${error instanceof Error ? error.message : "Unknown error"}`
            );
        }
    }

    async handleGetAssayInfo(args: unknown) {
        if (!isValidChemblIdArgs(args)) {
            throw new Error("Invalid ChEMBL ID arguments");
        }

        try {
            const response = await this.apiClient.get(`/assay/${args.chembl_id}.json`);
            return {
                chembl_id: args.chembl_id,
                assay_info: response.data,
            };
        } catch (error) {
            throw new Error(
                `Error getting assay info: ${error instanceof Error ? error.message : "Unknown error"}`
            );
        }
    }

    // Batch processing handler
    async handleBatchCompoundLookup(args: unknown) {
        if (!isValidBatchArgs(args)) {
            throw new Error("Invalid batch arguments");
        }

        try {
            const results = [];
            for (const chemblId of args.chembl_ids.slice(0, 10)) { // Limit to 10 for performance
                try {
                    const response = await this.apiClient.get(`/molecule/${chemblId}.json`);
                    results.push({ chembl_id: chemblId, data: response.data, success: true });
                } catch (error) {
                    results.push({
                        chembl_id: chemblId,
                        error: error instanceof Error ? error.message : "Unknown error",
                        success: false,
                    });
                }
            }

            return {
                batch_size: args.chembl_ids.length,
                processed: results.length,
                results: results,
            };
        } catch (error) {
            throw new Error(
                `Batch lookup failed: ${error instanceof Error ? error.message : "Unknown error"}`
            );
        }
    }


}

/**
 * Infer the tool name from the parameter structure since AgentCore Gateway
 * only sends parameters, not the tool name.
 */
function inferToolFromParameters(event: Record<string, unknown>): string {
    const eventKeys = new Set(Object.keys(event));

    // Tool inference based on parameter patterns (similar to FDA tool)

    // search_compounds - has query parameter
    if (eventKeys.has('query')) {
        return 'search_compounds';
    }

    // get_compound_info - has chembl_id parameter
    if (eventKeys.has('chembl_id')) {
        return 'get_compound_info';
    }

    // search_targets - has query and might have target_type
    if (eventKeys.has('query') && (eventKeys.has('target_type') || eventKeys.has('organism'))) {
        return 'search_targets';
    }

    // search_activities - has activity-related parameters
    if (eventKeys.has('target_chembl_id') || eventKeys.has('molecule_chembl_id') || eventKeys.has('activity_type')) {
        return 'search_activities';
    }

    // batch_compound_lookup - has chembl_ids array
    if (eventKeys.has('chembl_ids')) {
        return 'batch_compound_lookup';
    }

    // If only limit parameter or no specific parameters, default to search_compounds
    if (eventKeys.size === 0 || (eventKeys.size === 1 && eventKeys.has('limit'))) {
        return 'search_compounds';
    }

    console.log(`ChEMBL: Could not infer tool from parameters: ${Array.from(eventKeys)}`);
    return 'search_compounds'; // Default fallback
}

// Lambda handler function for AgentCore
export const handler = async (event: any): Promise<AgentCoreResponse> => {
    console.log("ChEMBL AgentCore Handler - Raw Event:", JSON.stringify(event, null, 2));

    const startTime = Date.now();

    // Handle different event formats (MCP vs custom AgentCore format)
    let tool_name: string;
    let parameters: Record<string, unknown>;
    let request_id: string;

    if (event.method === "tools/call" && event.params) {
        // MCP format
        tool_name = event.params.name;
        parameters = event.params.arguments || {};
        request_id = event.id || 'unknown';
        console.log("ChEMBL AgentCore Handler - Using MCP format");
    } else if (event.tool_name || event.toolName || event.name || event.action) {
        // Custom AgentCore format with explicit tool name
        tool_name = event.tool_name || event.toolName || event.name || event.action;
        parameters = event.parameters || event.params || event.input || event.arguments || {};
        request_id = event.request_id || event.requestId || event.id || 'unknown';
        console.log("ChEMBL AgentCore Handler - Using custom format with tool name");
    } else {
        // Gateway sends only parameters - infer tool from parameters (like FDA tool)
        console.log("ChEMBL AgentCore Handler - No tool name found, inferring from parameters");
        tool_name = inferToolFromParameters(event);
        parameters = event; // The entire event is the parameters
        request_id = 'inferred';
        console.log("ChEMBL AgentCore Handler - Inferred tool:", tool_name);
    }

    // Remove CHEMBL___ prefix if present (normalize tool names)
    const normalizedToolName = tool_name?.replace(/^CHEMBL___/, '') || tool_name;

    console.log("ChEMBL AgentCore Handler - Original tool_name:", tool_name);
    console.log("ChEMBL AgentCore Handler - Normalized tool_name:", normalizedToolName);
    console.log("ChEMBL AgentCore Handler - Parameters:", JSON.stringify(parameters, null, 2));

    const chemblServer = new ChEMBLServer();

    try {
        let result: unknown;

        switch (normalizedToolName) {
            // Core Chemical Search & Retrieval
            case "search_compounds":
                result = await chemblServer.handleSearchCompounds(parameters);
                break;
            case "get_compound_info":
                result = await chemblServer.handleGetCompoundInfo(parameters);
                break;
            case "get_compound_structure":
                result = await chemblServer.handleGetCompoundStructure(parameters);
                break;
            // Target Analysis & Drug Discovery
            case "search_targets":
                result = await chemblServer.handleSearchTargets(parameters);
                break;
            case "get_target_info":
                result = await chemblServer.handleGetTargetInfo(parameters);
                break;

            // Bioactivity & Assay Data
            case "search_activities":
                result = await chemblServer.handleSearchActivities(parameters);
                break;
            case "get_assay_info":
                result = await chemblServer.handleGetAssayInfo(parameters);
                break;



            // Advanced Search & Cross-References
            case "batch_compound_lookup":
                result = await chemblServer.handleBatchCompoundLookup(parameters);
                break;
            default:
                throw new Error(`Unknown tool: ${normalizedToolName} (original: ${tool_name})`);
        }

        const duration = Date.now() - startTime;
        console.log(`ChEMBL tool ${normalizedToolName} completed in ${duration}ms`);

        return {
            statusCode: 200,
            body: JSON.stringify({
                request_id,
                tool_name: normalizedToolName,
                result,
                execution_time_ms: duration,
            }),
        };
    } catch (error) {
        const duration = Date.now() - startTime;
        const errorMessage = error instanceof Error ? error.message : "Unknown error";

        console.error(`ChEMBL tool ${normalizedToolName} failed after ${duration}ms:`, errorMessage);

        return {
            statusCode: 500,
            body: JSON.stringify({
                request_id,
                tool_name: normalizedToolName,
                error: errorMessage,
                execution_time_ms: duration,
            }),
        };
    }
};