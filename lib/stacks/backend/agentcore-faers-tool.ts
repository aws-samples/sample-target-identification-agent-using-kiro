import { Duration, RemovalPolicy, Stack } from "aws-cdk-lib";
import { SecurityGroup, SubnetType, Vpc } from "aws-cdk-lib/aws-ec2";
import { CfnDatabase, CfnTable } from "aws-cdk-lib/aws-glue";
import { PolicyStatement, Role, ServicePrincipal, ManagedPolicy } from "aws-cdk-lib/aws-iam";
import { LogGroup, RetentionDays } from "aws-cdk-lib/aws-logs";
import { Bucket } from "aws-cdk-lib/aws-s3";
import { NagSuppressions } from "cdk-nag";
import { Construct } from "constructs";
import * as path from "path";
import { CommonPythonFunction } from "../../common/constructs/lambda";
import { CommonBucket } from "../../common/constructs/s3";

interface AgentcoreFAERSToolProps {
    vpc?: Vpc;
    securityGroup?: SecurityGroup;
}

export class AgentcoreFAERSTool extends Construct {
    public readonly faersLambdaFunction: CommonPythonFunction;
    public readonly faersLambdaArn: string;
    public readonly toolSchemaPath: string;
    public readonly faersDataBucket: Bucket;
    public readonly faersQueryResultsBucket: Bucket;
    public readonly faersDatabase: CfnDatabase;
    public readonly athenaWorkgroup: string;

    constructor(scope: Construct, id: string, props: AgentcoreFAERSToolProps = {}) {
        super(scope, id);

        const { vpc, securityGroup } = props;

        // Create S3 buckets for FAERS data storage
        this.faersDataBucket = new CommonBucket(this, "faersDataBucket", {
            bucketName: `faers-data-${this.node.addr.toLowerCase()}`,
        });

        this.faersQueryResultsBucket = new CommonBucket(this, "faersQueryResultsBucket", {
            bucketName: `faers-query-results-${this.node.addr.toLowerCase()}`,
        });

        // Create Glue database for FAERS data catalog
        this.faersDatabase = new CfnDatabase(this, "faersDatabase", {
            catalogId: Stack.of(this).account,
            databaseInput: {
                name: "faers_database",
                description: "AWS Glue database for FDA FAERS adverse event data",
            },
        });

        // Create Glue tables for FAERS data structure
        this.createFAERSGlueTables();

        // Note: Athena workgroup is created by deployment script (scripts/setup-athena-workgroup.py)

        // Create IAM role for Lambda function with Athena and Glue permissions
        const faersLambdaRole = new Role(this, "faersLambdaRole", {
            assumedBy: new ServicePrincipal("lambda.amazonaws.com"),
            managedPolicies: [
                ManagedPolicy.fromAwsManagedPolicyName("service-role/AWSLambdaBasicExecutionRole"),
                ...(vpc
                    ? [
                          ManagedPolicy.fromAwsManagedPolicyName(
                              "service-role/AWSLambdaVPCAccessExecutionRole"
                          ),
                      ]
                    : []),
            ],
        });

        // Add Athena permissions
        faersLambdaRole.addToPolicy(
            new PolicyStatement({
                actions: [
                    "athena:StartQueryExecution",
                    "athena:GetQueryExecution",
                    "athena:GetQueryResults",
                    "athena:StopQueryExecution",
                    "athena:GetWorkGroup",
                ],
                resources: [
                    `arn:aws:athena:${Stack.of(this).region}:${Stack.of(this).account}:workgroup/faers-queries`,
                ],
            })
        );

        // Add Glue permissions
        faersLambdaRole.addToPolicy(
            new PolicyStatement({
                actions: [
                    "glue:GetDatabase",
                    "glue:GetTable",
                    "glue:GetTables",
                    "glue:GetPartitions",
                    "glue:GetPartition",
                ],
                resources: [
                    `arn:aws:glue:${Stack.of(this).region}:${Stack.of(this).account}:catalog`,
                    `arn:aws:glue:${Stack.of(this).region}:${Stack.of(this).account}:database/${this.faersDatabase.ref}`,
                    `arn:aws:glue:${Stack.of(this).region}:${Stack.of(this).account}:table/${this.faersDatabase.ref}/*`,
                ],
            })
        );

        // Add S3 permissions for data access and query results
        faersLambdaRole.addToPolicy(
            new PolicyStatement({
                actions: ["s3:GetObject", "s3:ListBucket", "s3:GetBucketLocation"],
                resources: [this.faersDataBucket.bucketArn, `${this.faersDataBucket.bucketArn}/*`],
            })
        );

        faersLambdaRole.addToPolicy(
            new PolicyStatement({
                actions: [
                    "s3:GetObject",
                    "s3:PutObject",
                    "s3:DeleteObject",
                    "s3:ListBucket",
                    "s3:GetBucketLocation",
                ],
                resources: [
                    this.faersQueryResultsBucket.bucketArn,
                    `${this.faersQueryResultsBucket.bucketArn}/*`,
                ],
            })
        );

        // Set Athena workgroup name
        this.athenaWorkgroup = "faers-queries";

        // Create the FAERS Lambda function for Agentcore Gateway
        this.faersLambdaFunction = new CommonPythonFunction(this, "faersLambdaFunction", {
            entry: path.join(__dirname, "agentcore-tools/fda-faers-search"),
            description: "FDA FAERS Search Tool for Amazon Bedrock Agentcore Gateway",
            functionName: "agentcore-fda-faers-search-tool",
            role: faersLambdaRole,
            environment: {
                LOG_LEVEL: "INFO",
                FAERS_DATABASE_NAME: this.faersDatabase.ref,
                FAERS_DATA_BUCKET: this.faersDataBucket.bucketName,
                ATHENA_WORKGROUP: this.athenaWorkgroup,
                ATHENA_OUTPUT_LOCATION: `s3://${this.faersQueryResultsBucket.bucketName}/`,
            },
            memorySize: 2048,
            timeout: Duration.minutes(10), // FAERS queries can be complex
            ...(vpc && {
                vpc,
                vpcSubnets: {
                    subnetType: SubnetType.PRIVATE_WITH_EGRESS,
                },
                securityGroups: [securityGroup!],
            }),
        });

        // Create CloudWatch Log Group with proper retention
        new LogGroup(this, "faersLambdaLogGroup", {
            logGroupName: `/aws/lambda/${this.faersLambdaFunction.functionName}`,
            retention: RetentionDays.THREE_MONTHS,
            removalPolicy: RemovalPolicy.DESTROY,
        });

        // Store the Lambda ARN for Agentcore Gateway configuration
        this.faersLambdaArn = this.faersLambdaFunction.functionArn;

        // Store the tool schema path for reference
        this.toolSchemaPath = path.join(
            __dirname,
            "agentcore-tools/fda-faers-search/tool-schema.json"
        );

        // Add CDK Nag suppressions
        NagSuppressions.addResourceSuppressions(
            this.faersLambdaFunction,
            [
                {
                    id: "AwsSolutions-IAM4",
                    reason: "Lambda function requires managed policies for VPC and CloudWatch access.",
                },
            ],
            true
        );

        NagSuppressions.addResourceSuppressions(
            faersLambdaRole,
            [
                {
                    id: "AwsSolutions-IAM5",
                    reason: "Lambda function requires wildcard permissions for Glue table access and S3 object operations.",
                },
            ],
            true
        );
    }

    /**
     * Create Glue tables for all FAERS file types with proper schema definitions
     */
    private createFAERSGlueTables(): void {
        // Demographics table (DEMO)
        new CfnTable(this, "faersDemoTable", {
            catalogId: Stack.of(this).account,
            databaseName: this.faersDatabase.ref,
            tableInput: {
                name: "faers_demo",
                description: "FAERS Demographics data",
                tableType: "EXTERNAL_TABLE",
                parameters: {
                    classification: "parquet",
                    compressionType: "none",
                    typeOfData: "file",
                },
                storageDescriptor: {
                    columns: [
                        { name: "primaryid", type: "string" },
                        { name: "caseid", type: "string" },
                        { name: "caseversion", type: "string" },
                        { name: "i_f_code", type: "string" },
                        { name: "event_dt", type: "string" },
                        { name: "mfr_dt", type: "string" },
                        { name: "init_fda_dt", type: "string" },
                        { name: "fda_dt", type: "string" },
                        { name: "rept_cod", type: "string" },
                        { name: "auth_num", type: "string" },
                        { name: "mfr_num", type: "string" },
                        { name: "mfr_sndr", type: "string" },
                        { name: "lit_ref", type: "string" },
                        { name: "age", type: "string" },
                        { name: "age_cod", type: "string" },
                        { name: "age_grp", type: "string" },
                        { name: "sex", type: "string" },
                        { name: "e_sub", type: "string" },
                        { name: "wt", type: "string" },
                        { name: "wt_cod", type: "string" },
                        { name: "rept_dt", type: "string" },
                        { name: "to_mfr", type: "string" },
                        { name: "occp_cod", type: "string" },
                        { name: "reporter_country", type: "string" },
                        { name: "occr_country", type: "string" },
                    ],
                    location: `s3://${this.faersDataBucket.bucketName}/processed/demo/`,
                    inputFormat: "org.apache.hadoop.hive.ql.io.parquet.MapredParquetInputFormat",
                    outputFormat: "org.apache.hadoop.hive.ql.io.parquet.MapredParquetOutputFormat",
                    serdeInfo: {
                        serializationLibrary:
                            "org.apache.hadoop.hive.ql.io.parquet.serde.ParquetHiveSerDe",
                    },
                },
                partitionKeys: [
                    { name: "year", type: "string" },
                    { name: "quarter", type: "string" },
                ],
            },
        });

        // Drug table (DRUG)
        new CfnTable(this, "faersDrugTable", {
            catalogId: Stack.of(this).account,
            databaseName: this.faersDatabase.ref,
            tableInput: {
                name: "faers_drug",
                description: "FAERS Drug information data",
                tableType: "EXTERNAL_TABLE",
                parameters: {
                    classification: "parquet",
                    compressionType: "none",
                    typeOfData: "file",
                },
                storageDescriptor: {
                    columns: [
                        { name: "primaryid", type: "string" },
                        { name: "caseid", type: "string" },
                        { name: "drug_seq", type: "string" },
                        { name: "role_cod", type: "string" },
                        { name: "drugname", type: "string" },
                        { name: "prod_ai", type: "string" },
                        { name: "val_vbm", type: "string" },
                        { name: "route", type: "string" },
                        { name: "dose_vbm", type: "string" },
                        { name: "cum_dose_chr", type: "string" },
                        { name: "cum_dose_unit", type: "string" },
                        { name: "dechal", type: "string" },
                        { name: "rechal", type: "string" },
                        { name: "lot_num", type: "string" },
                        { name: "exp_dt", type: "string" },
                        { name: "nda_num", type: "string" },
                        { name: "dose_amt", type: "string" },
                        { name: "dose_unit", type: "string" },
                        { name: "dose_form", type: "string" },
                        { name: "dose_freq", type: "string" },
                    ],
                    location: `s3://${this.faersDataBucket.bucketName}/processed/drug/`,
                    inputFormat: "org.apache.hadoop.hive.ql.io.parquet.MapredParquetInputFormat",
                    outputFormat: "org.apache.hadoop.hive.ql.io.parquet.MapredParquetOutputFormat",
                    serdeInfo: {
                        serializationLibrary:
                            "org.apache.hadoop.hive.ql.io.parquet.serde.ParquetHiveSerDe",
                    },
                },
                partitionKeys: [
                    { name: "year", type: "string" },
                    { name: "quarter", type: "string" },
                ],
            },
        });

        // Reactions table (REAC)
        new CfnTable(this, "faersReacTable", {
            catalogId: Stack.of(this).account,
            databaseName: this.faersDatabase.ref,
            tableInput: {
                name: "faers_reac",
                description: "FAERS Adverse reactions data",
                tableType: "EXTERNAL_TABLE",
                parameters: {
                    classification: "parquet",
                    compressionType: "none",
                    typeOfData: "file",
                },
                storageDescriptor: {
                    columns: [
                        { name: "primaryid", type: "string" },
                        { name: "caseid", type: "string" },
                        { name: "pt", type: "string" },
                        { name: "drug_rec_act", type: "string" },
                    ],
                    location: `s3://${this.faersDataBucket.bucketName}/processed/reac/`,
                    inputFormat: "org.apache.hadoop.hive.ql.io.parquet.MapredParquetInputFormat",
                    outputFormat: "org.apache.hadoop.hive.ql.io.parquet.MapredParquetOutputFormat",
                    serdeInfo: {
                        serializationLibrary:
                            "org.apache.hadoop.hive.ql.io.parquet.serde.ParquetHiveSerDe",
                    },
                },
                partitionKeys: [
                    { name: "year", type: "string" },
                    { name: "quarter", type: "string" },
                ],
            },
        });

        // Outcomes table (OUTC)
        new CfnTable(this, "faersOutcTable", {
            catalogId: Stack.of(this).account,
            databaseName: this.faersDatabase.ref,
            tableInput: {
                name: "faers_outc",
                description: "FAERS Patient outcomes data",
                tableType: "EXTERNAL_TABLE",
                parameters: {
                    classification: "parquet",
                    compressionType: "none",
                    typeOfData: "file",
                },
                storageDescriptor: {
                    columns: [
                        { name: "primaryid", type: "string" },
                        { name: "caseid", type: "string" },
                        { name: "outc_cod", type: "string" },
                    ],
                    location: `s3://${this.faersDataBucket.bucketName}/processed/outc/`,
                    inputFormat: "org.apache.hadoop.hive.ql.io.parquet.MapredParquetInputFormat",
                    outputFormat: "org.apache.hadoop.hive.ql.io.parquet.MapredParquetOutputFormat",
                    serdeInfo: {
                        serializationLibrary:
                            "org.apache.hadoop.hive.ql.io.parquet.serde.ParquetHiveSerDe",
                    },
                },
                partitionKeys: [
                    { name: "year", type: "string" },
                    { name: "quarter", type: "string" },
                ],
            },
        });

        // Report Sources table (RPSR)
        new CfnTable(this, "faersRpsrTable", {
            catalogId: Stack.of(this).account,
            databaseName: this.faersDatabase.ref,
            tableInput: {
                name: "faers_rpsr",
                description: "FAERS Report sources data",
                tableType: "EXTERNAL_TABLE",
                parameters: {
                    classification: "parquet",
                    compressionType: "none",
                    typeOfData: "file",
                },
                storageDescriptor: {
                    columns: [
                        { name: "primaryid", type: "string" },
                        { name: "caseid", type: "string" },
                        { name: "rpsr_cod", type: "string" },
                    ],
                    location: `s3://${this.faersDataBucket.bucketName}/processed/rpsr/`,
                    inputFormat: "org.apache.hadoop.hive.ql.io.parquet.MapredParquetInputFormat",
                    outputFormat: "org.apache.hadoop.hive.ql.io.parquet.MapredParquetOutputFormat",
                    serdeInfo: {
                        serializationLibrary:
                            "org.apache.hadoop.hive.ql.io.parquet.serde.ParquetHiveSerDe",
                    },
                },
                partitionKeys: [
                    { name: "year", type: "string" },
                    { name: "quarter", type: "string" },
                ],
            },
        });

        // Therapy dates table (THER)
        new CfnTable(this, "faersTherTable", {
            catalogId: Stack.of(this).account,
            databaseName: this.faersDatabase.ref,
            tableInput: {
                name: "faers_ther",
                description: "FAERS Therapy dates data",
                tableType: "EXTERNAL_TABLE",
                parameters: {
                    classification: "parquet",
                    compressionType: "none",
                    typeOfData: "file",
                },
                storageDescriptor: {
                    columns: [
                        { name: "primaryid", type: "string" },
                        { name: "caseid", type: "string" },
                        { name: "dsg_drug_seq", type: "string" },
                        { name: "start_dt", type: "string" },
                        { name: "end_dt", type: "string" },
                        { name: "dur", type: "string" },
                        { name: "dur_cod", type: "string" },
                    ],
                    location: `s3://${this.faersDataBucket.bucketName}/processed/ther/`,
                    inputFormat: "org.apache.hadoop.hive.ql.io.parquet.MapredParquetInputFormat",
                    outputFormat: "org.apache.hadoop.hive.ql.io.parquet.MapredParquetOutputFormat",
                    serdeInfo: {
                        serializationLibrary:
                            "org.apache.hadoop.hive.ql.io.parquet.serde.ParquetHiveSerDe",
                    },
                },
                partitionKeys: [
                    { name: "year", type: "string" },
                    { name: "quarter", type: "string" },
                ],
            },
        });

        // Indications table (INDI)
        new CfnTable(this, "faersIndiTable", {
            catalogId: Stack.of(this).account,
            databaseName: this.faersDatabase.ref,
            tableInput: {
                name: "faers_indi",
                description: "FAERS Drug indications data",
                tableType: "EXTERNAL_TABLE",
                parameters: {
                    classification: "parquet",
                    compressionType: "none",
                    typeOfData: "file",
                },
                storageDescriptor: {
                    columns: [
                        { name: "primaryid", type: "string" },
                        { name: "caseid", type: "string" },
                        { name: "indi_drug_seq", type: "string" },
                        { name: "indi_pt", type: "string" },
                    ],
                    location: `s3://${this.faersDataBucket.bucketName}/processed/indi/`,
                    inputFormat: "org.apache.hadoop.hive.ql.io.parquet.MapredParquetInputFormat",
                    outputFormat: "org.apache.hadoop.hive.ql.io.parquet.MapredParquetOutputFormat",
                    serdeInfo: {
                        serializationLibrary:
                            "org.apache.hadoop.hive.ql.io.parquet.serde.ParquetHiveSerDe",
                    },
                },
                partitionKeys: [
                    { name: "year", type: "string" },
                    { name: "quarter", type: "string" },
                ],
            },
        });
    }

    /**
     * Get the tool schema for Agentcore Gateway configuration
     */
    public getToolSchema(): Record<string, unknown> {
        // eslint-disable-next-line @typescript-eslint/no-require-imports
        const fs = require("fs");
        const schemaPath = path.join(
            __dirname,
            "agentcore-tools/fda-faers-search/tool-schema.json"
        );
        return JSON.parse(fs.readFileSync(schemaPath, "utf8")) as Record<string, unknown>;
    }

    /**
     * Get the configuration object for creating an Agentcore Gateway target
     */
    public getAgentcoreTargetConfig(): {
        name: string;
        description: string;
        targetType: string;
        lambdaArn: string;
        toolSchema: Record<string, unknown>;
    } {
        return {
            name: "FAERSSearchTool",
            description:
                "FDA FAERS Search Tool for adverse event analysis and drug safety assessment",
            targetType: "lambda",
            lambdaArn: this.faersLambdaArn,
            toolSchema: this.getToolSchema(),
        };
    }
}
