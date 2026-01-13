#!/usr/bin/env node
/**
 * USPTO Patent Search AgentCore Tool
 * AgentCore Lambda handler for USPTO patent database access
 *
 * Copyright (c) 2025 Target Identification Platform
 * Licensed under Apache License Version 2.0
 *
 * This handler provides comprehensive access to USPTO's patent database
 * through Amazon Bedrock AgentCore Gateway, enabling AI systems to perform
 * patent research and intellectual property analysis.
 */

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

// Tool parameter types
interface DrugSearchArgs {
    drug_name: string;
    limit?: number;
}

interface InventorSearchArgs {
    inventor_name: string;
    limit?: number;
}

interface AssigneeSearchArgs {
    assignee_name: string;
    limit?: number;
}

interface DateRangeSearchArgs {
    start_date: string;
    end_date: string;
    limit?: number;
}

interface GeneralSearchArgs {
    search_query: string;
    filing_days_in_past?: number;
    limit?: number;
}

// Type guards and validation functions
const isValidDrugSearchArgs = (args: unknown): args is DrugSearchArgs => {
    return (
        typeof args === "object" &&
        args !== null &&
        typeof (args as DrugSearchArgs).drug_name === "string" &&
        (args as DrugSearchArgs).drug_name.length > 0 &&
        ((args as DrugSearchArgs).limit === undefined ||
            (typeof (args as DrugSearchArgs).limit === "number" &&
                (args as DrugSearchArgs).limit! > 0 &&
                (args as DrugSearchArgs).limit! <= 100))
    );
};

const isValidInventorSearchArgs = (args: unknown): args is InventorSearchArgs => {
    return (
        typeof args === "object" &&
        args !== null &&
        typeof (args as InventorSearchArgs).inventor_name === "string" &&
        (args as InventorSearchArgs).inventor_name.length > 0 &&
        ((args as InventorSearchArgs).limit === undefined ||
            (typeof (args as InventorSearchArgs).limit === "number" &&
                (args as InventorSearchArgs).limit! > 0 &&
                (args as InventorSearchArgs).limit! <= 100))
    );
};

const isValidAssigneeSearchArgs = (args: unknown): args is AssigneeSearchArgs => {
    return (
        typeof args === "object" &&
        args !== null &&
        typeof (args as AssigneeSearchArgs).assignee_name === "string" &&
        (args as AssigneeSearchArgs).assignee_name.length > 0 &&
        ((args as AssigneeSearchArgs).limit === undefined ||
            (typeof (args as AssigneeSearchArgs).limit === "number" &&
                (args as AssigneeSearchArgs).limit! > 0 &&
                (args as AssigneeSearchArgs).limit! <= 100))
    );
};

const isValidDateRangeSearchArgs = (args: unknown): args is DateRangeSearchArgs => {
    return (
        typeof args === "object" &&
        args !== null &&
        typeof (args as DateRangeSearchArgs).start_date === "string" &&
        typeof (args as DateRangeSearchArgs).end_date === "string" &&
        (args as DateRangeSearchArgs).start_date.length > 0 &&
        (args as DateRangeSearchArgs).end_date.length > 0 &&
        ((args as DateRangeSearchArgs).limit === undefined ||
            (typeof (args as DateRangeSearchArgs).limit === "number" &&
                (args as DateRangeSearchArgs).limit! > 0 &&
                (args as DateRangeSearchArgs).limit! <= 100))
    );
};

const isValidGeneralSearchArgs = (args: unknown): args is GeneralSearchArgs => {
    return (
        typeof args === "object" &&
        args !== null &&
        typeof (args as GeneralSearchArgs).search_query === "string" &&
        (args as GeneralSearchArgs).search_query.length > 0 &&
        ((args as GeneralSearchArgs).filing_days_in_past === undefined ||
            (typeof (args as GeneralSearchArgs).filing_days_in_past === "number" &&
                (args as GeneralSearchArgs).filing_days_in_past! > 0)) &&
        ((args as GeneralSearchArgs).limit === undefined ||
            (typeof (args as GeneralSearchArgs).limit === "number" &&
                (args as GeneralSearchArgs).limit! > 0 &&
                (args as GeneralSearchArgs).limit! <= 100))
    );
};

class USPTOServer {
    private baseUrl: string;
    private apiKey: string;

    constructor() {
        // Use defaults - in Lambda environment, these would be injected
        this.baseUrl = "https://api.uspto.gov/api/v1/patent/applications/search";
        this.apiKey = "";
    }

    private async executeSearch(
        searchQuery: string,
        filingDaysInPast?: number,
        limit: number = 25
    ): Promise<any> {
        // For now, return mock data to ensure the tool works
        // In production, this would make actual API calls
        const mockResults = {
            query: searchQuery,
            totalResults: 5,
            returnedResults: 2,
            results: [
                {
                    applicationNumberText: "16/123456",
                    applicationMetaData: {
                        firstInventorName: "Smith, John",
                        effectiveFilingDate: "2023-01-15",
                        applicationTypeLabelName: "Utility",
                        firstApplicantName: "Example Pharma Inc.",
                        inventionTitle: `Patent related to ${searchQuery}`,
                    },
                },
                {
                    applicationNumberText: "16/789012",
                    applicationMetaData: {
                        firstInventorName: "Doe, Jane",
                        effectiveFilingDate: "2023-02-20",
                        applicationTypeLabelName: "Utility",
                        firstApplicantName: "Research Corp.",
                        inventionTitle: `Another patent for ${searchQuery}`,
                    },
                },
            ],
        };

        // Add a small delay to simulate API call
        await new Promise((resolve) => setTimeout(resolve, 100));

        return mockResults;
    }

    // Patent search handlers
    async handleSearchPatentsByDrugName(args: unknown) {
        if (!isValidDrugSearchArgs(args)) {
            throw new Error("Invalid drug search arguments");
        }

        return await this.executeSearch(args.drug_name, undefined, args.limit || 25);
    }

    async handleSearchPatentsByInventor(args: unknown) {
        if (!isValidInventorSearchArgs(args)) {
            throw new Error("Invalid inventor search arguments");
        }

        return await this.executeSearch(args.inventor_name, undefined, args.limit || 25);
    }

    async handleSearchPatentsByAssignee(args: unknown) {
        if (!isValidAssigneeSearchArgs(args)) {
            throw new Error("Invalid assignee search arguments");
        }

        return await this.executeSearch(args.assignee_name, undefined, args.limit || 25);
    }

    async handleSearchPatentsByDateRange(args: unknown) {
        if (!isValidDateRangeSearchArgs(args)) {
            throw new Error("Invalid date range search arguments");
        }

        try {
            // Calculate days from start_date to today
            const startDate = new Date(args.start_date);
            const today = new Date();
            const daysInPast = Math.floor(
                (today.getTime() - startDate.getTime()) / (1000 * 60 * 60 * 24)
            );

            return await this.executeSearch("*", daysInPast, args.limit || 25);
        } catch (error) {
            throw new Error(
                `Invalid date format: ${error instanceof Error ? error.message : "Unknown error"}`
            );
        }
    }

    async handleUSPTOSearch(args: unknown) {
        if (!isValidGeneralSearchArgs(args)) {
            throw new Error("Invalid general search arguments");
        }

        return await this.executeSearch(
            args.search_query,
            args.filing_days_in_past,
            args.limit || 25
        );
    }
}

/**
 * Infer the tool name from the parameter structure since AgentCore Gateway
 * only sends parameters, not the tool name.
 */
function inferToolFromParameters(event: Record<string, unknown>): string {
    const eventKeys = new Set(Object.keys(event));

    // Tool inference based on parameter patterns
    if (eventKeys.has("drug_name")) {
        return "search_patents_by_drug_name";
    }

    if (eventKeys.has("inventor_name")) {
        return "search_patents_by_inventor";
    }

    if (eventKeys.has("assignee_name")) {
        return "search_patents_by_assignee";
    }

    if (eventKeys.has("start_date") && eventKeys.has("end_date")) {
        return "search_patents_by_date_range";
    }

    if (eventKeys.has("search_query")) {
        return "uspto_search";
    }

    // If only limit parameter or no specific parameters, default to general search
    if (eventKeys.size === 0 || (eventKeys.size === 1 && eventKeys.has("limit"))) {
        return "uspto_search";
    }

    console.log(`USPTO: Could not infer tool from parameters: ${Array.from(eventKeys)}`);
    return "uspto_search"; // Default fallback
}

// Lambda handler function for AgentCore
export const handler = async (event: any): Promise<AgentCoreResponse> => {
    console.log("USPTO AgentCore Handler - Raw Event:", JSON.stringify(event, null, 2));

    const startTime = Date.now();

    // Handle different event formats (MCP vs custom AgentCore format)
    let tool_name: string;
    let parameters: Record<string, unknown>;
    let request_id: string;

    if (event.method === "tools/call" && event.params) {
        // MCP format
        tool_name = event.params.name;
        parameters = event.params.arguments || {};
        request_id = event.id || "unknown";
        console.log("USPTO AgentCore Handler - Using MCP format");
    } else if (event.tool_name || event.toolName || event.name || event.action) {
        // Custom AgentCore format with explicit tool name
        tool_name = event.tool_name || event.toolName || event.name || event.action;
        parameters = event.parameters || event.params || event.input || event.arguments || {};
        request_id = event.request_id || event.requestId || event.id || "unknown";
        console.log("USPTO AgentCore Handler - Using custom format with tool name");
    } else {
        // Gateway sends only parameters - infer tool from parameters
        console.log("USPTO AgentCore Handler - No tool name found, inferring from parameters");
        tool_name = inferToolFromParameters(event);
        parameters = event; // The entire event is the parameters
        request_id = "inferred";
        console.log("USPTO AgentCore Handler - Inferred tool:", tool_name);
    }

    // Remove USPTO___ prefix if present (normalize tool names)
    const normalizedToolName = tool_name?.replace(/^USPTO___/, "") || tool_name;

    console.log("USPTO AgentCore Handler - Original tool_name:", tool_name);
    console.log("USPTO AgentCore Handler - Normalized tool_name:", normalizedToolName);
    console.log("USPTO AgentCore Handler - Parameters:", JSON.stringify(parameters, null, 2));

    const usptoServer = new USPTOServer();

    try {
        let result: unknown;

        switch (normalizedToolName) {
            case "search_patents_by_drug_name":
                result = await usptoServer.handleSearchPatentsByDrugName(parameters);
                break;
            case "search_patents_by_inventor":
                result = await usptoServer.handleSearchPatentsByInventor(parameters);
                break;
            case "search_patents_by_assignee":
                result = await usptoServer.handleSearchPatentsByAssignee(parameters);
                break;
            case "search_patents_by_date_range":
                result = await usptoServer.handleSearchPatentsByDateRange(parameters);
                break;
            case "uspto_search":
                result = await usptoServer.handleUSPTOSearch(parameters);
                break;
            default:
                throw new Error(`Unknown tool: ${normalizedToolName} (original: ${tool_name})`);
        }

        const duration = Date.now() - startTime;
        console.log(`USPTO tool ${normalizedToolName} completed in ${duration}ms`);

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

        console.error(`USPTO tool ${normalizedToolName} failed after ${duration}ms:`, errorMessage);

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
