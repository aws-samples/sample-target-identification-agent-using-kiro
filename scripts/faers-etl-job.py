#!/usr/bin/env python3
"""
FAERS ETL Job - Convert pipe-delimited FAERS files to Parquet format

This script processes FDA FAERS quarterly data files from pipe-delimited format
to Parquet format with proper partitioning by year and quarter for optimal
Athena query performance.

Usage:
    python faers-etl-job.py --input-bucket faers-raw-data --output-bucket faers-processed-data --year 2024 --quarter Q1
"""

import argparse
import boto3
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
import logging
import sys
from typing import Dict
import tempfile
import os

# Configure logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


class FAERSETLProcessor:
    """Process FAERS data files from pipe-delimited to Parquet format"""

    # FAERS file type definitions with expected columns
    FAERS_SCHEMAS = {
        "DEMO": {
            "columns": [
                "primaryid",
                "caseid",
                "caseversion",
                "i_f_code",
                "event_dt",
                "mfr_dt",
                "init_fda_dt",
                "fda_dt",
                "rept_cod",
                "auth_num",
                "mfr_num",
                "mfr_sndr",
                "lit_ref",
                "age",
                "age_cod",
                "age_grp",
                "sex",
                "e_sub",
                "wt",
                "wt_cod",
                "rept_dt",
                "to_mfr",
                "occp_cod",
                "reporter_country",
                "occr_country",
            ],
            "output_path": "demo",
        },
        "DRUG": {
            "columns": [
                "primaryid",
                "caseid",
                "drug_seq",
                "role_cod",
                "drugname",
                "prod_ai",
                "val_vbm",
                "route",
                "dose_vbm",
                "cum_dose_chr",
                "cum_dose_unit",
                "dechal",
                "rechal",
                "lot_num",
                "exp_dt",
                "nda_num",
                "dose_amt",
                "dose_unit",
                "dose_form",
                "dose_freq",
            ],
            "output_path": "drug",
        },
        "REAC": {
            "columns": ["primaryid", "caseid", "pt", "drug_rec_act"],
            "output_path": "reac",
        },
        "OUTC": {"columns": ["primaryid", "caseid", "outc_cod"], "output_path": "outc"},
        "RPSR": {"columns": ["primaryid", "caseid", "rpsr_cod"], "output_path": "rpsr"},
        "THER": {
            "columns": [
                "primaryid",
                "caseid",
                "dsg_drug_seq",
                "start_dt",
                "end_dt",
                "dur",
                "dur_cod",
            ],
            "output_path": "ther",
        },
        "INDI": {
            "columns": ["primaryid", "caseid", "indi_drug_seq", "indi_pt"],
            "output_path": "indi",
        },
    }

    def __init__(self, input_bucket: str, output_bucket: str):
        """Initialize the ETL processor"""
        self.input_bucket = input_bucket
        self.output_bucket = output_bucket
        self.s3_client = boto3.client("s3")

    def validate_faers_file(self, df: pd.DataFrame, file_type: str) -> bool:
        """Validate FAERS file structure and data quality"""
        try:
            expected_columns = self.FAERS_SCHEMAS[file_type]["columns"]

            # Check if all expected columns are present
            missing_columns = set(expected_columns) - set(df.columns)
            if missing_columns:
                logger.warning(f"Missing columns in {file_type}: {missing_columns}")
                # Add missing columns with null values
                for col in missing_columns:
                    df[col] = None

            # Check for required fields
            if file_type in ["DEMO", "DRUG", "REAC"]:
                if df["primaryid"].isnull().any():
                    logger.error(f"Found null primaryid values in {file_type}")
                    return False

            # Validate data types and clean data
            df = self._clean_faers_data(df, file_type)

            logger.info(f"Validated {file_type} file: {len(df)} records")
            return True

        except Exception as e:
            logger.error(f"Validation failed for {file_type}: {str(e)}")
            return False

    def _clean_faers_data(self, df: pd.DataFrame, file_type: str) -> pd.DataFrame:
        """Clean and standardize FAERS data"""
        # Convert all columns to string type for consistency
        for col in df.columns:
            df[col] = df[col].astype(str)

        # Replace empty strings and 'nan' with None
        df = df.replace(["", "nan", "NaN", "NULL"], None)

        # Specific cleaning for different file types
        if file_type == "DEMO":
            # Standardize age groups
            age_group_mapping = {
                "N": "Neonate",
                "I": "Infant",
                "C": "Child",
                "A": "Adult",
                "E": "Elderly",
            }
            df["age_grp"] = df["age_grp"].map(age_group_mapping).fillna(df["age_grp"])

            # Standardize sex codes
            sex_mapping = {"M": "Male", "F": "Female", "UNK": "Unknown"}
            df["sex"] = df["sex"].map(sex_mapping).fillna(df["sex"])

        elif file_type == "DRUG":
            # Clean drug names - remove extra whitespace and standardize case
            df["drugname"] = df["drugname"].str.strip().str.upper()
            df["prod_ai"] = df["prod_ai"].str.strip().str.upper()

        elif file_type == "REAC":
            # Clean adverse event terms
            df["pt"] = df["pt"].str.strip()

        return df

    def process_faers_file(self, file_key: str, year: str, quarter: str) -> bool:
        """Process a single FAERS file from S3"""
        try:
            # Determine file type from filename
            file_type = None
            for ftype in self.FAERS_SCHEMAS.keys():
                if ftype in file_key.upper():
                    file_type = ftype
                    break

            if not file_type:
                logger.warning(f"Unknown file type for {file_key}")
                return False

            logger.info(f"Processing {file_type} file: {file_key}")

            # Download file from S3
            with tempfile.NamedTemporaryFile(mode="w+b", delete=False) as temp_file:
                self.s3_client.download_fileobj(self.input_bucket, file_key, temp_file)
                temp_file.flush()  # Ensure data is written to disk
                temp_file_path = temp_file.name  # nosemgrep: tempfile-without-flush

            try:
                # Read pipe-delimited file
                df = pd.read_csv(
                    temp_file_path,
                    delimiter="|",
                    dtype=str,
                    na_values=["", "NULL", "null"],
                    keep_default_na=False,
                    encoding="utf-8",
                    on_bad_lines="skip",
                )

                # Validate and clean data
                if not self.validate_faers_file(df, file_type):
                    return False

                # Add partition columns
                df["year"] = year
                df["quarter"] = quarter

                # Convert to Parquet and upload to S3
                output_path = self.FAERS_SCHEMAS[file_type]["output_path"]
                parquet_key = f"processed/{output_path}/year={year}/quarter={quarter}/{file_type.lower()}.parquet"

                # Write to temporary parquet file
                with tempfile.NamedTemporaryFile(
                    suffix=".parquet", delete=False
                ) as parquet_temp:
                    parquet_temp.flush()  # Ensure file is ready for writing
                    parquet_temp_path = parquet_temp.name  # nosemgrep: tempfile-without-flush

                # Write parquet file with compression
                table = pa.Table.from_pandas(df)
                pq.write_table(
                    table,
                    parquet_temp_path,
                    compression="snappy",
                    use_dictionary=True,
                    row_group_size=50000,
                )

                # Upload to S3
                self.s3_client.upload_file(
                    parquet_temp_path, self.output_bucket, parquet_key
                )

                logger.info(
                    f"Successfully processed {file_type}: {len(df)} records -> s3://{self.output_bucket}/{parquet_key}"
                )

                # Clean up temporary files
                os.unlink(parquet_temp_path)

                return True

            finally:
                # Clean up temporary input file
                os.unlink(temp_file_path)

        except Exception as e:
            logger.error(f"Error processing {file_key}: {str(e)}")
            return False

    def process_quarter_data(self, year: str, quarter: str) -> Dict[str, bool]:
        """Process all FAERS files for a specific quarter"""
        logger.info(f"Processing FAERS data for {year} {quarter}")

        # List files in the input bucket for this quarter
        prefix = f"raw/year={year}/quarter={quarter}/"

        try:
            response = self.s3_client.list_objects_v2(
                Bucket=self.input_bucket, Prefix=prefix
            )

            if "Contents" not in response:
                logger.warning(f"No files found for {year} {quarter}")
                return {}

            results = {}
            for obj in response["Contents"]:
                file_key = obj["Key"]
                if file_key.endswith(".txt"):
                    success = self.process_faers_file(file_key, year, quarter)
                    results[file_key] = success

            return results

        except Exception as e:
            logger.error(f"Error listing files for {year} {quarter}: {str(e)}")
            return {}

    def create_glue_partitions(self, year: str, quarter: str) -> bool:
        """Create Glue catalog partitions for the processed data"""
        try:
            glue_client = boto3.client("glue")
            database_name = "faers_database"

            for file_type, schema in self.FAERS_SCHEMAS.items():
                table_name = f"faers_{schema['output_path']}"

                try:
                    glue_client.create_partition(
                        DatabaseName=database_name,
                        TableName=table_name,
                        PartitionInput={
                            "Values": [year, quarter],
                            "StorageDescriptor": {
                                "Columns": [
                                    {"Name": col, "Type": "string"}
                                    for col in schema["columns"]
                                ],
                                "Location": f"s3://{self.output_bucket}/processed/{schema['output_path']}/year={year}/quarter={quarter}/",
                                "InputFormat": "org.apache.hadoop.hive.ql.io.parquet.MapredParquetInputFormat",
                                "OutputFormat": "org.apache.hadoop.hive.ql.io.parquet.MapredParquetOutputFormat",
                                "SerdeInfo": {
                                    "SerializationLibrary": "org.apache.hadoop.hive.ql.io.parquet.serde.ParquetHiveSerDe"
                                },
                            },
                        },
                    )
                    logger.info(f"Created partition for {table_name}: {year}/{quarter}")

                except glue_client.exceptions.AlreadyExistsException:
                    logger.info(
                        f"Partition already exists for {table_name}: {year}/{quarter}"
                    )

                except Exception as e:
                    logger.error(f"Error creating partition for {table_name}: {str(e)}")

            return True

        except Exception as e:
            logger.error(f"Error creating Glue partitions: {str(e)}")
            return False


def main():
    """Main ETL execution function"""
    parser = argparse.ArgumentParser(
        description="FAERS ETL Job - Convert pipe-delimited files to Parquet"
    )
    parser.add_argument(
        "--input-bucket", required=True, help="S3 bucket containing raw FAERS files"
    )
    parser.add_argument(
        "--output-bucket", required=True, help="S3 bucket for processed Parquet files"
    )
    parser.add_argument("--year", required=True, help="Year to process (e.g., 2024)")
    parser.add_argument(
        "--quarter", required=True, help="Quarter to process (e.g., Q1)"
    )
    parser.add_argument(
        "--create-partitions",
        action="store_true",
        help="Create Glue catalog partitions",
    )

    args = parser.parse_args()

    # Initialize ETL processor
    processor = FAERSETLProcessor(args.input_bucket, args.output_bucket)

    # Process the quarter data
    results = processor.process_quarter_data(args.year, args.quarter)

    # Report results
    successful_files = [f for f, success in results.items() if success]
    failed_files = [f for f, success in results.items() if not success]

    logger.info(f"ETL Summary for {args.year} {args.quarter}:")
    logger.info(f"  Successful files: {len(successful_files)}")
    logger.info(f"  Failed files: {len(failed_files)}")

    if failed_files:
        logger.error(f"Failed files: {failed_files}")

    # Create Glue partitions if requested
    if args.create_partitions and successful_files:
        processor.create_glue_partitions(args.year, args.quarter)

    # Exit with error code if any files failed
    if failed_files:
        sys.exit(1)

    logger.info("ETL job completed successfully")


if __name__ == "__main__":
    main()
