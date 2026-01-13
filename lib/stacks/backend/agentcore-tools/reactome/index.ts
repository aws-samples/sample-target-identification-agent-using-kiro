#!/usr/bin/env node
/**
 * Reactome AgentCore Tool
 * AgentCore Lambda handler for Reactome pathway and systems biology data
 *
 * Copyright (c) 2025 Augmented Nature
 * Licensed under MIT License - see LICENSE file for details
 *
 * Developed by Augmented Nature - https://augmentednature.ai
 * https://github.com/Augmented-Nature/Reactome-MCP-Server/tree/main
 *
 * This handler provides comprehensive access to Reactome's curated biological pathway data
 * through Amazon Bedrock AgentCore Gateway, enabling AI systems to perform systems biology analysis.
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

// Reactome API response types
interface ReactomeSearchEntry {
    stId?: string;
    id?: string;
    name?: string;
    displayName?: string;
    exactType?: string;
    typeName?: string;
    species?: ReactomeSpecies[] | ReactomeSpecies | string;
    summation?: string;
    schemaClass?: string;
    identifier?: string;
    hasEvent?: ReactomeEvent[];
}

interface ReactomeSpecies {
    name?: string;
    displayName?: string;
}

interface ReactomeEvent {
    stId?: string;
    dbId?: string;
    name?: string;
    displayName?: string;
    schemaClass?: string;
}

interface ReactomeSearchGroup {
    typeName?: string;
    entries?: ReactomeSearchEntry[];
}

interface ReactomeSearchResponse {
    results?: ReactomeSearchGroup[];
    numberOfMatches?: number;
}

interface ReactomePathwayDetails {
    stId?: string;
    dbId?: string;
    name?: string;
    displayName?: string;
    schemaClass?: string;
    species?: ReactomeSpecies[];
    hasEvent?: ReactomeEvent[];
    summation?: string;
}

// Tool parameter types
interface SearchArgs {
    query: string;
    type?: string;
    size?: number;
}

interface IdArgs {
    id: string;
}

interface GeneArgs {
    gene: string;
    species?: string;
}

interface DiseaseArgs {
    disease: string;
    size?: number;
}

interface InteractionArgs {
    pathwayId: string;
    interactionType?: string;
}

// Removed unused ToolResult interface - response structure is handled directly in the handler

// Type guards and validation functions
const isValidSearchArgs = (args: unknown): args is SearchArgs => {
    return (
        typeof args === "object" &&
        args !== null &&
        typeof (args as SearchArgs).query === "string" &&
        (args as SearchArgs).query.length > 0 &&
        ((args as SearchArgs).type === undefined ||
            ["pathway", "reaction", "protein", "complex", "disease"].includes(
                (args as SearchArgs).type!
            )) &&
        ((args as SearchArgs).size === undefined ||
            (typeof (args as SearchArgs).size === "number" &&
                (args as SearchArgs).size! > 0 &&
                (args as SearchArgs).size! <= 100))
    );
};

const isValidIdArgs = (args: unknown): args is IdArgs => {
    return (
        typeof args === "object" &&
        args !== null &&
        typeof (args as IdArgs).id === "string" &&
        (args as IdArgs).id.length > 0
    );
};

const isValidGeneArgs = (args: unknown): args is GeneArgs => {
    return (
        typeof args === "object" &&
        args !== null &&
        typeof (args as GeneArgs).gene === "string" &&
        (args as GeneArgs).gene.length > 0 &&
        ((args as GeneArgs).species === undefined || typeof (args as GeneArgs).species === "string")
    );
};

const isValidDiseaseArgs = (args: unknown): args is DiseaseArgs => {
    return (
        typeof args === "object" &&
        args !== null &&
        typeof (args as DiseaseArgs).disease === "string" &&
        (args as DiseaseArgs).disease.length > 0 &&
        ((args as DiseaseArgs).size === undefined ||
            (typeof (args as DiseaseArgs).size === "number" &&
                (args as DiseaseArgs).size! > 0 &&
                (args as DiseaseArgs).size! <= 100))
    );
};

const isValidInteractionArgs = (args: unknown): args is InteractionArgs => {
    return (
        typeof args === "object" &&
        args !== null &&
        typeof (args as InteractionArgs).pathwayId === "string" &&
        (args as InteractionArgs).pathwayId.length > 0 &&
        ((args as InteractionArgs).interactionType === undefined ||
            ["protein-protein", "regulatory", "catalysis", "all"].includes(
                (args as InteractionArgs).interactionType!
            ))
    );
};

class ReactomeServer {
    private apiClient: AxiosInstance;

    constructor() {
        // Initialize Reactome Content Service API client
        this.apiClient = axios.create({
            baseURL: process.env.REACTOME_API_BASE_URL || "https://reactome.org/ContentService",
            timeout: 30000,
            headers: {
                "User-Agent": "Reactome-AgentCore-Tool/1.0.0",
                "Content-Type": "application/json",
            },
        });
    }

    private async resolvePathwayId(identifier: string): Promise<string | null> {
        // If it's already a stable identifier, return it
        if (identifier.match(/^R-[A-Z]{3}-\d+$/)) {
            return identifier;
        }

        // Search for the pathway by name
        try {
            const searchResponse = await this.apiClient.get("/search/query", {
                params: {
                    query: identifier,
                    types: "Pathway",
                    cluster: true,
                },
            });

            if (
                searchResponse.data.results &&
                searchResponse.data.results.length > 0 &&
                searchResponse.data.results[0].entries &&
                searchResponse.data.results[0].entries.length > 0
            ) {
                const resolvedId = searchResponse.data.results[0].entries[0].stId;
                return resolvedId;
            }
        } catch {
            // Silently handle pathway resolution errors
        }

        return null;
    }

    async handleSearchPathways(args: unknown) {
        if (!isValidSearchArgs(args)) {
            throw new Error("Invalid search arguments");
        }

        try {
            const params: Record<string, unknown> = {
                query: args.query,
                cluster: true,
            };

            if (args.type) {
                params.types = args.type;
            }

            const response = await this.apiClient.get("/search/query", { params });

            // Extract entries from all result groups
            let allEntries: ReactomeSearchEntry[] = [];
            const searchData = response.data as ReactomeSearchResponse;
            if (searchData.results) {
                for (const group of searchData.results) {
                    if (group.entries) {
                        allEntries = allEntries.concat(group.entries);
                    }
                }
            }

            // Filter by type if specified
            if (args.type) {
                const typeFilter = args.type.toLowerCase();
                allEntries = allEntries.filter(
                    (entry: ReactomeSearchEntry) =>
                        entry.exactType?.toLowerCase().includes(typeFilter) ||
                        entry.typeName?.toLowerCase().includes(typeFilter)
                );
            }

            // Limit results if specified
            if (args.size) {
                allEntries = allEntries.slice(0, args.size);
            }

            const formattedResults = {
                query: args.query,
                totalResults: searchData.numberOfMatches || 0,
                returnedResults: allEntries.length,
                results: allEntries.map((item: ReactomeSearchEntry) => ({
                    id: item.stId || item.id,
                    name: item.name?.replace(/<[^>]*>/g, "") || "Unknown", // Remove HTML tags
                    type: item.exactType || item.typeName || "Unknown",
                    species: Array.isArray(item.species)
                        ? (item.species[0] as ReactomeSpecies)?.name ||
                        (item.species[0] as ReactomeSpecies)?.displayName
                        : item.species || "Unknown",
                    description:
                        (item.summation?.substring(0, 200) || "No description available") + "...",
                    url: `https://reactome.org/content/detail/${item.stId || item.id}`,
                })),
            };

            return formattedResults;
        } catch (error) {
            throw new Error(
                `Error searching pathways: ${error instanceof Error ? error.message : "Unknown error"}`
            );
        }
    }

    async handleGetPathwayDetails(args: unknown) {
        if (!isValidIdArgs(args)) {
            throw new Error("Pathway ID is required");
        }

        try {
            // Resolve pathway ID if it's a name
            const pathwayId = await this.resolvePathwayId(args.id);
            if (!pathwayId) {
                throw new Error(
                    `No pathway found for identifier: ${args.id}. Try using a Reactome stable identifier (e.g., R-HSA-1640170) or search for the pathway first`
                );
            }

            // Get basic pathway information
            const basicInfo = await this.apiClient.get(`/data/query/${pathwayId}`);

            // Try to get additional pathway data using alternative endpoints
            let components = null;
            let participants = null;

            try {
                // Try the events endpoint
                const eventsResponse = await this.apiClient.get(`/data/events/${pathwayId}`);
                components = eventsResponse.data;
            } catch {
                // Ignore component fetch errors
            }

            try {
                // Try the participants endpoint with different format
                const participantsResponse = await this.apiClient.get(
                    `/data/participants/${pathwayId}`
                );
                participants = participantsResponse.data;
            } catch {
                // Ignore participants fetch errors
            }

            const pathwayDetails = {
                id: pathwayId,
                originalQuery: args.id,
                basicInfo: basicInfo.data,
                components: components || "Components data not available via API",
                participants: participants || "Participants data not available via API",
                url: `https://reactome.org/content/detail/${pathwayId}`,
                diagramUrl: `https://reactome.org/PathwayBrowser/#/${pathwayId}`,
                note: "Some detailed information may not be available through the current API endpoints",
            };

            return pathwayDetails;
        } catch (error) {
            throw new Error(
                `Error getting pathway details: ${error instanceof Error ? error.message : "Unknown error"}`
            );
        }
    }

    async handleFindPathwaysByGene(args: unknown) {
        if (!isValidGeneArgs(args)) {
            throw new Error("Invalid gene arguments");
        }

        try {
            // First search for the gene/protein entity
            const searchResponse = await this.apiClient.get("/search/query", {
                params: {
                    query: args.gene,
                    types: "Protein",
                    cluster: true,
                },
            });

            // Extract protein entries from result groups
            let proteinEntries: ReactomeSearchEntry[] = [];
            const searchData = searchResponse.data as ReactomeSearchResponse;
            if (searchData.results) {
                for (const group of searchData.results) {
                    if (group.typeName === "Protein" && group.entries) {
                        proteinEntries = proteinEntries.concat(group.entries);
                    }
                }
            }

            // Filter by species if specified
            if (args.species) {
                proteinEntries = proteinEntries.filter((entry: ReactomeSearchEntry) =>
                    Array.isArray(entry.species)
                        ? entry.species.some((s: ReactomeSpecies | string) => {
                            const speciesName =
                                typeof s === "string" ? s : s.name || s.displayName || "";
                            return speciesName
                                .toLowerCase()
                                .includes(args.species!.toLowerCase());
                        })
                        : (typeof entry.species === "string"
                            ? entry.species
                            : (entry.species as ReactomeSpecies)?.name ||
                            (entry.species as ReactomeSpecies)?.displayName ||
                            ""
                        )
                            ?.toLowerCase()
                            .includes(args.species!.toLowerCase())
                );
            }

            if (proteinEntries.length === 0) {
                return {
                    gene: args.gene,
                    species: args.species || "Homo sapiens",
                    message: "No protein entity found for this gene",
                    pathways: [],
                };
            }

            // Get the first matching protein
            const protein = proteinEntries[0];

            // Find pathways containing this protein
            const pathwaysResponse = await this.apiClient.get(
                `/data/pathways/low/entity/${protein.stId}`
            );

            const pathwaysData = pathwaysResponse.data as ReactomePathwayDetails[];
            const result = {
                gene: args.gene,
                protein: {
                    id: protein.stId,
                    name: protein.name,
                    species: Array.isArray(protein.species)
                        ? (protein.species[0] as ReactomeSpecies)?.name
                        : (protein.species as ReactomeSpecies)?.name,
                },
                pathwayCount: pathwaysData?.length || 0,
                pathways:
                    pathwaysData?.map((pathway: ReactomePathwayDetails) => ({
                        id: pathway.stId,
                        name: pathway.name,
                        species: pathway.species?.[0]?.name,
                        url: `https://reactome.org/content/detail/${pathway.stId}`,
                    })) || [],
            };

            return result;
        } catch (error) {
            throw new Error(
                `Error finding pathways by gene: ${error instanceof Error ? error.message : "Unknown error"}`
            );
        }
    }

    async handleFindPathwaysByDisease(args: unknown) {
        if (!isValidDiseaseArgs(args)) {
            throw new Error("Invalid disease arguments");
        }

        try {
            // Search for disease-related pathways
            const searchResponse = await this.apiClient.get("/search/query", {
                params: {
                    query: args.disease,
                    types: "Pathway",
                    cluster: true,
                },
            });

            // Extract pathway entries from result groups
            let pathwayEntries: ReactomeSearchEntry[] = [];
            const searchData = searchResponse.data as ReactomeSearchResponse;
            if (searchData.results) {
                for (const group of searchData.results) {
                    if (group.typeName === "Pathway" && group.entries) {
                        pathwayEntries = pathwayEntries.concat(group.entries);
                    }
                }
            }

            // Limit results if specified
            if (args.size) {
                pathwayEntries = pathwayEntries.slice(0, args.size);
            }

            const diseasePathways = {
                disease: args.disease,
                pathwayCount: pathwayEntries.length,
                pathways: pathwayEntries.map((pathway: ReactomeSearchEntry) => ({
                    id: pathway.stId || pathway.id,
                    name: pathway.name?.replace(/<[^>]*>/g, "") || "Unknown",
                    type: pathway.exactType || pathway.typeName || "Unknown",
                    species: Array.isArray(pathway.species)
                        ? (pathway.species[0] as ReactomeSpecies)?.name ||
                        (pathway.species[0] as ReactomeSpecies)?.displayName
                        : pathway.species || "Unknown",
                    description:
                        (pathway.summation?.substring(0, 200) || "No description available") +
                        "...",
                    url: `https://reactome.org/content/detail/${pathway.stId || pathway.id}`,
                })),
            };

            return diseasePathways;
        } catch (error) {
            throw new Error(
                `Error finding pathways by disease: ${error instanceof Error ? error.message : "Unknown error"}`
            );
        }
    }

    async handleGetPathwayHierarchy(args: unknown) {
        if (!isValidIdArgs(args)) {
            throw new Error("Pathway ID is required");
        }

        try {
            // Resolve pathway ID if it's a name
            const pathwayId = await this.resolvePathwayId(args.id);
            if (!pathwayId) {
                throw new Error(
                    `No pathway found for identifier: ${args.id}. Try using a Reactome stable identifier (e.g., R-HSA-1640170) or search for the pathway first`
                );
            }

            // Get basic pathway information first
            const pathwayInfo = await this.apiClient.get(`/data/query/${pathwayId}`);

            // Try alternative endpoints for hierarchy
            let ancestors: ReactomePathwayDetails[] = [];
            let children: { id: string; name: string; type: string }[] = [];

            try {
                // Try to get orthologous events (related pathways)
                const orthologousResponse = await this.apiClient.get(
                    `/data/orthologous/${pathwayId}/pathways`
                );
                ancestors = orthologousResponse.data || [];
            } catch {
                // Try to extract hierarchy info from basic pathway data
                const pathwayData = pathwayInfo.data as ReactomePathwayDetails;
                if (pathwayData.hasEvent) {
                    children = pathwayData.hasEvent.map((event: ReactomeEvent) => ({
                        id: event.stId || event.dbId || "unknown",
                        name: event.displayName || event.name || "Unknown Event",
                        type: event.schemaClass || "Event",
                    }));
                }
            }

            const pathwayData = pathwayInfo.data as ReactomePathwayDetails;
            const hierarchy = {
                pathwayId: pathwayId,
                originalQuery: args.id,
                basicInfo: {
                    name: pathwayData.displayName || pathwayData.name,
                    type: pathwayData.schemaClass,
                    species: pathwayData.species?.[0]?.displayName,
                },
                ancestors:
                    ancestors.length > 0
                        ? ancestors.slice(0, 10).map((ancestor: ReactomePathwayDetails) => ({
                            id: ancestor.stId || ancestor.dbId,
                            name: ancestor.displayName || ancestor.name,
                            type: ancestor.schemaClass || "Pathway",
                        }))
                        : "Ancestor information not available via current API",
                children:
                    children.length > 0
                        ? children.slice(0, 10)
                        : "Child pathway information not available via current API",
                note: "Hierarchy data may be limited due to API endpoint availability",
            };

            return hierarchy;
        } catch (error) {
            throw new Error(
                `Error getting pathway hierarchy: ${error instanceof Error ? error.message : "Unknown error"}`
            );
        }
    }

    async handleGetPathwayParticipants(args: unknown) {
        if (!isValidIdArgs(args)) {
            throw new Error("Pathway ID is required");
        }

        try {
            // Resolve pathway ID if it's a name
            const pathwayId = await this.resolvePathwayId(args.id);
            if (!pathwayId) {
                throw new Error(
                    `No pathway found for identifier: ${args.id}. Try using a Reactome stable identifier (e.g., R-HSA-1640170) or search for the pathway first`
                );
            }

            // Try alternative approaches for getting participants
            let participants: ReactomeSearchEntry[] = [];

            try {
                // Try the working endpoint for participating molecules
                const response = await this.apiClient.get(
                    `/data/pathway/${pathwayId}/participatingMolecules`
                );
                participants = response.data || [];
            } catch {
                try {
                    // Alternative: get pathway details and extract participants from events
                    const pathwayDetails = await this.apiClient.get(`/data/query/${pathwayId}`);
                    const pathwayData = pathwayDetails.data as ReactomePathwayDetails;
                    if (pathwayData.hasEvent) {
                        participants = pathwayData.hasEvent.map((event: ReactomeEvent) => ({
                            stId: event.stId || event.dbId,
                            name: event.displayName || event.name,
                            schemaClass: event.schemaClass,
                            identifier: event.stId || event.dbId,
                        }));
                    }
                } catch {
                    // Final fallback: return pathway basic info
                    const basicInfo = await this.apiClient.get(`/data/query/${pathwayId}`);
                    const basicData = basicInfo.data as ReactomePathwayDetails;
                    return {
                        pathwayId: pathwayId,
                        originalQuery: args.id,
                        basicInfo: {
                            name: basicData.displayName || basicData.name,
                            type: basicData.schemaClass,
                            species: basicData.species?.[0]?.displayName,
                        },
                        participantCount: 0,
                        participants: "Participants data not available via current API endpoints",
                        note: "Use search_pathways or get_pathway_details for alternative pathway information",
                    };
                }
            }

            const result = {
                pathwayId: pathwayId,
                originalQuery: args.id,
                participantCount: participants.length,
                participants: participants.slice(0, 50).map((participant: ReactomeSearchEntry) => ({
                    id: participant.stId,
                    name: participant.name || participant.displayName,
                    type: participant.schemaClass,
                    species: Array.isArray(participant.species)
                        ? participant.species[0]?.name || participant.species[0]?.displayName
                        : (participant.species as ReactomeSpecies)?.name ||
                        (participant.species as ReactomeSpecies)?.displayName,
                    identifier: participant.identifier,
                    url: `https://reactome.org/content/detail/${participant.stId}`,
                })),
            };

            return result;
        } catch (error) {
            throw new Error(
                `Error getting pathway participants: ${error instanceof Error ? error.message : "Unknown error"}`
            );
        }
    }

    async handleGetPathwayReactions(args: unknown) {
        if (!isValidIdArgs(args)) {
            throw new Error("Pathway ID is required");
        }

        try {
            // Resolve pathway ID if it's a name
            const pathwayId = await this.resolvePathwayId(args.id);
            if (!pathwayId) {
                throw new Error(
                    `No pathway found for identifier: ${args.id}. Try using a Reactome stable identifier (e.g., R-HSA-1640170) or search for the pathway first`
                );
            }

            const response = await this.apiClient.get(`/data/pathway/${pathwayId}/containedEvents`);

            // Filter for reactions only
            const eventsData = response.data as ReactomeEvent[];
            const reactions =
                eventsData?.filter(
                    (event: ReactomeEvent) =>
                        event.schemaClass === "Reaction" || event.schemaClass === "BlackBoxEvent"
                ) || [];

            const pathwayReactions = {
                pathwayId: pathwayId,
                originalQuery: args.id,
                reactionCount: reactions.length,
                reactions: reactions.map((reaction: ReactomeEvent) => ({
                    id: reaction.stId,
                    name: reaction.name,
                    type: reaction.schemaClass,
                    url: `https://reactome.org/content/detail/${reaction.stId}`,
                })),
            };

            return pathwayReactions;
        } catch (error) {
            throw new Error(
                `Error getting pathway reactions: ${error instanceof Error ? error.message : "Unknown error"}`
            );
        }
    }

    async handleGetProteinInteractions(args: unknown) {
        if (!isValidInteractionArgs(args)) {
            throw new Error("Invalid interaction arguments");
        }

        try {
            // Resolve pathway ID if it's a name
            const pathwayId = await this.resolvePathwayId(args.pathwayId);
            if (!pathwayId) {
                throw new Error(
                    `No pathway found for identifier: ${args.pathwayId}. Try using a Reactome stable identifier (e.g., R-HSA-1640170) or search for the pathway first`
                );
            }

            // Get pathway participants first
            let participants: ReactomeSearchEntry[] = [];
            try {
                const response = await this.apiClient.get(
                    `/data/pathway/${pathwayId}/participatingMolecules`
                );
                participants = response.data || [];
            } catch {
                // Fallback to basic pathway info
                const pathwayDetails = await this.apiClient.get(`/data/query/${pathwayId}`);
                const pathwayData = pathwayDetails.data as ReactomePathwayDetails;
                if (pathwayData.hasEvent) {
                    participants = pathwayData.hasEvent;
                }
            }

            // Filter for protein interactions based on type
            const interactionType = args.interactionType || "all";
            const interactions = participants.filter(
                (p: ReactomeSearchEntry) =>
                    p.schemaClass === "Complex" ||
                    p.schemaClass === "EntitySet" ||
                    interactionType === "all" ||
                    p.schemaClass?.toLowerCase().includes(interactionType)
            );

            return {
                pathwayId: pathwayId,
                originalQuery: args.pathwayId,
                interactionType: interactionType,
                interactionCount: interactions.length,
                interactions: interactions.slice(0, 50).map((interaction: ReactomeSearchEntry) => ({
                    id: interaction.stId,
                    name: interaction.name || interaction.displayName,
                    type: interaction.schemaClass,
                    url: `https://reactome.org/content/detail/${interaction.stId}`,
                })),
                note: "Protein interaction data may be limited by current API endpoint availability",
            };
        } catch (error) {
            throw new Error(
                `Error getting protein interactions: ${error instanceof Error ? error.message : "Unknown error"}`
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

    // Tool inference based on parameter patterns

    // search_pathways - has query parameter (and optionally type, size)
    if (eventKeys.has('query') && !eventKeys.has('gene') && !eventKeys.has('disease')) {
        return 'search_pathways';
    }

    // get_pathway_details - has id parameter only
    if (eventKeys.has('id') && eventKeys.size <= 2) { // id + maybe other small params
        return 'get_pathway_details';
    }

    // find_pathways_by_gene - has gene parameter
    if (eventKeys.has('gene')) {
        return 'find_pathways_by_gene';
    }

    // find_pathways_by_disease - has disease parameter
    if (eventKeys.has('disease')) {
        return 'find_pathways_by_disease';
    }

    // get_pathway_hierarchy - has id parameter and might be called for hierarchy
    if (eventKeys.has('id') && (eventKeys.has('hierarchy') || eventKeys.size === 1)) {
        return 'get_pathway_hierarchy';
    }

    // get_pathway_participants - has id parameter and participants-related context
    if (eventKeys.has('id') && (eventKeys.has('participants') || eventKeys.has('molecules'))) {
        return 'get_pathway_participants';
    }

    // get_pathway_reactions - has id parameter and reactions-related context
    if (eventKeys.has('id') && (eventKeys.has('reactions') || eventKeys.has('events'))) {
        return 'get_pathway_reactions';
    }

    // get_protein_interactions - has pathwayId parameter
    if (eventKeys.has('pathwayId')) {
        return 'get_protein_interactions';
    }

    // Default fallback based on most common parameters
    if (eventKeys.has('query')) {
        return 'search_pathways';
    }

    if (eventKeys.has('id')) {
        return 'get_pathway_details';
    }

    console.log(`Reactome: Could not infer tool from parameters: ${Array.from(eventKeys)}`);
    return 'search_pathways'; // Default fallback
}

// Lambda handler function for AgentCore
export const handler = async (event: any): Promise<AgentCoreResponse> => {
    console.log("Reactome AgentCore Handler - Raw Event:", JSON.stringify(event, null, 2));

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
        console.log("Reactome AgentCore Handler - Using MCP format");
    } else if (event.tool_name || event.toolName || event.name || event.action) {
        // Custom AgentCore format with explicit tool name
        tool_name = event.tool_name || event.toolName || event.name || event.action;
        parameters = event.parameters || event.params || event.input || event.arguments || {};
        request_id = event.request_id || event.requestId || event.id || 'unknown';
        console.log("Reactome AgentCore Handler - Using custom format with tool name");
    } else {
        // Gateway sends only parameters - infer tool from parameters (like FDA/ChEMBL tools)
        console.log("Reactome AgentCore Handler - No tool name found, inferring from parameters");
        tool_name = inferToolFromParameters(event);
        parameters = event; // The entire event is the parameters
        request_id = 'inferred';
        console.log("Reactome AgentCore Handler - Inferred tool:", tool_name);
    }

    // Remove REACTOME___ prefix if present (normalize tool names)
    const normalizedToolName = tool_name?.replace(/^REACTOME___/, '') || tool_name;

    console.log("Reactome AgentCore Handler - Original tool_name:", tool_name);
    console.log("Reactome AgentCore Handler - Normalized tool_name:", normalizedToolName);
    console.log("Reactome AgentCore Handler - Parameters:", JSON.stringify(parameters, null, 2));

    const reactomeServer = new ReactomeServer();

    try {
        let result: unknown;

        switch (normalizedToolName) {
            case "search_pathways":
                result = await reactomeServer.handleSearchPathways(parameters);
                break;
            case "get_pathway_details":
                result = await reactomeServer.handleGetPathwayDetails(parameters);
                break;
            case "find_pathways_by_gene":
                result = await reactomeServer.handleFindPathwaysByGene(parameters);
                break;
            case "find_pathways_by_disease":
                result = await reactomeServer.handleFindPathwaysByDisease(parameters);
                break;
            case "get_pathway_hierarchy":
                result = await reactomeServer.handleGetPathwayHierarchy(parameters);
                break;
            case "get_pathway_participants":
                result = await reactomeServer.handleGetPathwayParticipants(parameters);
                break;
            case "get_pathway_reactions":
                result = await reactomeServer.handleGetPathwayReactions(parameters);
                break;
            case "get_protein_interactions":
                result = await reactomeServer.handleGetProteinInteractions(parameters);
                break;
            default:
                throw new Error(`Unknown tool: ${normalizedToolName} (original: ${tool_name})`);
        }

        const executionTime = Date.now() - startTime;
        const response: AgentCoreResponse = {
            statusCode: 200,
            body: JSON.stringify({
                success: true,
                data: result,
                metadata: {
                    tool_name: normalizedToolName,
                    execution_time_ms: executionTime,
                    request_id: request_id,
                    timestamp: new Date().toISOString(),
                },
            }),
        };

        console.log("Reactome AgentCore Handler - Response:", JSON.stringify(response, null, 2));
        return response;
    } catch (error) {
        const executionTime = Date.now() - startTime;
        const errorMessage = error instanceof Error ? error.message : "Unknown error";

        const response: AgentCoreResponse = {
            statusCode: 200, // AgentCore expects 200 for tool responses
            body: JSON.stringify({
                success: false,
                error: errorMessage,
                metadata: {
                    tool_name: normalizedToolName,
                    execution_time_ms: executionTime,
                    request_id: request_id,
                    timestamp: new Date().toISOString(),
                },
            }),
        };

        console.log(
            "Reactome AgentCore Handler - Error Response:",
            JSON.stringify(response, null, 2)
        );
        return response;
    }
};
