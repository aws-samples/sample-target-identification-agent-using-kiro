import { StackProps, Stage } from "aws-cdk-lib";
import { NagSuppressions } from "cdk-nag";
import { Construct } from "constructs";
import { CommonStack } from "../../common/constructs/stack";
import { AgentcoreStringProteinDBTool } from "./agentcore-string-protein-db-tool";
import { AgentcoreAlphaFoldTool } from "./agentcore-alphafold-tool";
import { AgentcoreFDATool } from "./agentcore-fda-tool";
import { AgentcoreReactomeTool } from "./agentcore-reactome-tool";
import { AgentcorePubMedTool } from "./agentcore-pubmed-tool";
import { AgentcoreChemblTool } from "./agentcore-chembl-tool";
// import { AgentcoreFAERSTool } from "./agentcore-faers-tool";
import { AgentcoreClinicalTrialsTool } from "./agentcore-clinicaltrials-tool";
import { AgentcoreClinicalTrialsGateway } from "./agentcore-clinicaltrials-gateway";
import { AgentcoreDatabaseGateway } from "./agentcore-database-gateway";
import { AgentcoreMemory } from "./agentcore-memory";
import { AgentcoreStream } from "./agentcore-stream";
import { AgentcoreUnifiedResearchAgent } from "./agentcore-unified-research-agent";
import { Auth } from "./auth";
import { GraphApi } from "./graph-api";
import { Networking } from "./networking";
import { RestApi } from "./rest-api";
import { Storage } from "./storage";

interface BackendProps extends StackProps {
    urls: string[];
}

export class Backend extends CommonStack {
    public readonly environmentVariables: Record<string, string>;
    public readonly agentcoreStringProteinDBTool: AgentcoreStringProteinDBTool;
    public readonly agentcoreAlphaFoldTool: AgentcoreAlphaFoldTool;
    public readonly agentcoreFDATool: AgentcoreFDATool;
    public readonly agentcoreReactomeTool: AgentcoreReactomeTool;
    public readonly agentcorePubMedTool: AgentcorePubMedTool;
    public readonly agentcoreChemblTool: AgentcoreChemblTool;
    // public readonly agentcoreFAERSTool: AgentcoreFAERSTool;
    public readonly agentcoreClinicalTrialsTool: AgentcoreClinicalTrialsTool;
    public readonly agentcoreClinicalTrialsGateway: AgentcoreClinicalTrialsGateway;
    public readonly agentcoreDatabaseGateway: AgentcoreDatabaseGateway;
    public readonly agentcoreUnifiedResearchAgent: AgentcoreUnifiedResearchAgent;
    public readonly agentcoreStream: AgentcoreStream;
    public readonly agentcoreMemory: AgentcoreMemory;

    constructor(scope: Construct, id: string, props: BackendProps) {
        super(scope, id, props);

        const { urls } = props;

        const networking = new Networking(this, "networking");

        const auth = new Auth(this, "auth", {
            urls,
        });

        const storage = new Storage(this, "storage", {
            urls,
        });
        storage.storageBucket.grantReadWrite(auth.identityPool.authenticatedRole);

        const graphApi = new GraphApi(this, "graphApi", {
            userPool: auth.userPool,
            regionalWebAclArn: auth.regionalWebAclArn,
            vpc: networking.vpc,
            securityGroup: networking.securityGroup,
        });

        const restApi = new RestApi(this, "restApi", {
            urls,
            userPool: auth.userPool,
            regionalWebAclArn: auth.regionalWebAclArn,
            vpc: networking.vpc,
            securityGroup: networking.securityGroup,
        });

        // Create STRING Protein Database Tool for Agentcore Gateway
        this.agentcoreStringProteinDBTool = new AgentcoreStringProteinDBTool(
            this,
            "agentcoreStringProteinDBTool",
            {
                vpc: networking.vpc,
                securityGroup: networking.securityGroup,
            }
        );

        // Create AlphaFold MCP Server for Agentcore Gateway
        this.agentcoreAlphaFoldTool = new AgentcoreAlphaFoldTool(this, "agentcoreAlphaFoldTool", {
            vpc: networking.vpc,
            securityGroup: networking.securityGroup,
        });

        // Create FDA Drug Search Tool for Agentcore Gateway
        this.agentcoreFDATool = new AgentcoreFDATool(this, "agentcoreFDATool", {
            vpc: networking.vpc,
            securityGroup: networking.securityGroup,
        });

        // Create Reactome Pathway Analysis Tool for Agentcore Gateway
        this.agentcoreReactomeTool = new AgentcoreReactomeTool(this, "agentcoreReactomeTool", {
            vpc: networking.vpc,
            securityGroup: networking.securityGroup,
        });

        // Create PubMed Literature Search Tool for Agentcore Gateway
        this.agentcorePubMedTool = new AgentcorePubMedTool(this, "agentcorePubMedTool", {
            vpc: networking.vpc,
            securityGroup: networking.securityGroup,
        });

        // Create FAERS Adverse Events Tool for Agentcore Gateway
        // this.agentcoreFAERSTool = new AgentcoreFAERSTool(this, "agentcoreFAERSTool", {
        //     vpc: networking.vpc,
        //     securityGroup: networking.securityGroup,
        // });

        // Create ChEMBL Chemical Database Tool for Agentcore Gateway
        this.agentcoreChemblTool = new AgentcoreChemblTool(this, "agentcoreChemblTool", {
            vpc: networking.vpc,
            securityGroup: networking.securityGroup,
        });

        // Create ClinicalTrials Search Tool for Agentcore Gateway
        this.agentcoreClinicalTrialsTool = new AgentcoreClinicalTrialsTool(
            this,
            "agentcoreClinicalTrialsTool",
            {
                vpc: networking.vpc,
                securityGroup: networking.securityGroup,
            }
        );

        // Create Database Gateway with 30+ biomedical database tools
        this.agentcoreDatabaseGateway = new AgentcoreDatabaseGateway(
            this,
            "agentcoreDatabaseGateway",
            {
                vpc: networking.vpc,
                securityGroup: networking.securityGroup,
            }
        );

        // Create AgentCore Memory for conversation history
        this.agentcoreMemory = new AgentcoreMemory(this, "agentcoreMemory", {
            userPool: auth.userPool,
            allowedOrigins: urls,
            webAclArn: auth.regionalWebAclArn,
            storageBucket: storage.storageBucket,
            vpc: networking.vpc,
            securityGroup: networking.securityGroup,
        });

        // Create Unified Research Agent Runtime using CDK L2 construct
        // Integrates with Database Gateway for access to 30+ biomedical database tools
        this.agentcoreUnifiedResearchAgent = new AgentcoreUnifiedResearchAgent(
            this,
            "agentcoreUnifiedResearchAgent",
            {
                memoryId: this.agentcoreMemory.memoryId,
                gateway: this.agentcoreDatabaseGateway,
            }
        );

        // Create AgentCore Stream for unified-research-agent integration
        this.agentcoreStream = new AgentcoreStream(this, "agentcoreStream", {
            agentRuntime: this.agentcoreUnifiedResearchAgent.runtime,
            identityPoolAuthenticatedRole: auth.identityPool.authenticatedRole,
            allowedOrigins: urls,
            memorySaveFunctionName: this.agentcoreMemory.saveConversationFunction.functionName,
        });

        NagSuppressions.addStackSuppressions(this, [
            {
                id: "AwsSolutions-IAM4",
                reason: "Lambda functions require managed policies to interface with the vpc.",
            },
        ]);

        this.environmentVariables = {
            VITE_REGION: this.region!,
            VITE_ENVIRONMENT: Stage.of(this)?.stageName || "unknown",
            VITE_BUILD_TIMESTAMP: new Date().toISOString(),
            VITE_BUILD_NUMBER: process.env.npm_package_version || "0.0.0",
            VITE_CALLBACK_URL: urls[0],
            VITE_USER_POOL_ID: auth.userPool.userPoolId,
            ...(auth.userPoolDomain && {
                VITE_USER_POOL_DOMAIN_URL: auth.userPoolDomain.baseUrl().replace("https://", ""),
            }),
            VITE_USER_POOL_CLIENT_ID: auth.userPoolClient.userPoolClientId,
            VITE_IDENTITY_POOL_ID: auth.identityPool.identityPoolId,
            CODEGEN_GRAPH_API_ID: graphApi.amplifiedGraphApi.apiId,
            VITE_GRAPH_API_URL: graphApi.amplifiedGraphApi.graphqlUrl,
            VITE_REST_API_URL: restApi.restApi.url,
            VITE_STORAGE_BUCKET_NAME: storage.storageBucket.bucketName,
            VITE_STREAM_FUNCTION_URL: this.agentcoreStream.url,
            VITE_MEMORY_API_URL: this.agentcoreMemory.api.url,
            // Agentcore Tool Lambda ARNs for Gateway configuration
            AGENTCORE_STRING_PROTEIN_DB_LAMBDA_ARN:
                this.agentcoreStringProteinDBTool.stringProteinDBLambdaArn,
            AGENTCORE_ALPHAFOLD_LAMBDA_ARN: this.agentcoreAlphaFoldTool.alphaFoldLambdaArn,
            AGENTCORE_FDA_LAMBDA_ARN: this.agentcoreFDATool.fdaLambdaArn,
            AGENTCORE_REACTOME_LAMBDA_ARN: this.agentcoreReactomeTool.reactomeLambdaArn,
            AGENTCORE_PUBMED_LAMBDA_ARN: this.agentcorePubMedTool.pubmedLambdaArn,
            AGENTCORE_CHEMBL_LAMBDA_ARN: this.agentcoreChemblTool.chemblLambdaArn,
            // AGENTCORE_FAERS_LAMBDA_ARN: this.agentcoreFAERSTool.faersLambdaArn,
            AGENTCORE_CLINICALTRIALS_LAMBDA_ARN:
                this.agentcoreClinicalTrialsTool.clinicalTrialsLambdaArn,
            // Agentcore Unified Research Agent Runtime ARN
            AGENTCORE_UNIFIED_RESEARCH_AGENT_ARN:
                this.agentcoreUnifiedResearchAgent.runtimeArn,
            // Agentcore Database Gateway configuration
            AGENTCORE_DATABASE_GATEWAY_ID: this.agentcoreDatabaseGateway.gatewayId,
            AGENTCORE_DATABASE_GATEWAY_URL: this.agentcoreDatabaseGateway.gatewayUrl,
            AGENTCORE_DATABASE_GATEWAY_LAMBDA_ARN: this.agentcoreDatabaseGateway.lambdaArn,
            // Gateway-Runtime integration status
            AGENTCORE_GATEWAY_INTEGRATED: this.agentcoreUnifiedResearchAgent.gatewayIntegrated ? "true" : "false",
            // FAERS infrastructure details
            // FAERS_DATA_BUCKET: this.agentcoreFAERSTool.faersDataBucket.bucketName,
            // FAERS_QUERY_RESULTS_BUCKET: this.agentcoreFAERSTool.faersQueryResultsBucket.bucketName,
            // FAERS_DATABASE_NAME: this.agentcoreFAERSTool.faersDatabase.ref,
            // FAERS_ATHENA_WORKGROUP: this.agentcoreFAERSTool.athenaWorkgroup,
        };
    }
}

// Export AgentCore tool constructs for external usage
export { AgentcoreStringProteinDBTool } from "./agentcore-string-protein-db-tool";
export { AgentcoreAlphaFoldTool } from "./agentcore-alphafold-tool";
export { AgentcoreChemblTool } from "./agentcore-chembl-tool";
export { AgentcoreFDATool } from "./agentcore-fda-tool";
// export { AgentcoreFAERSTool } from "./agentcore-faers-tool";
export { AgentcoreReactomeTool } from "./agentcore-reactome-tool";
export { AgentcorePubMedTool } from "./agentcore-pubmed-tool";
export { AgentcoreClinicalTrialsTool } from "./agentcore-clinicaltrials-tool";
export { AgentcoreStream } from "./agentcore-stream";
export { AgentcoreUnifiedResearchAgent } from "./agentcore-unified-research-agent";
export { AgentcoreDatabaseGateway } from "./agentcore-database-gateway";
