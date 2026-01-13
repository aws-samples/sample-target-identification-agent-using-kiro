#!/usr/bin/env python3
"""
Setup script for creating Athena workgroup for FAERS queries.

This script should be run after CDK deployment to create the Athena workgroup
that the FAERS Lambda function will use for queries.

Usage:
    python scripts/setup-athena-workgroup.py --region us-east-1 --query-results-bucket faers-query-results-bucket-name
"""

import argparse
import boto3
import sys
from botocore.exceptions import ClientError


def create_athena_workgroup(
    region: str, workgroup_name: str, query_results_bucket: str
) -> bool:
    """
    Create Athena workgroup for FAERS queries

    Args:
        region: AWS region
        workgroup_name: Name of the workgroup to create
        query_results_bucket: S3 bucket name for query results

    Returns:
        True if successful, False otherwise
    """

    try:
        athena_client = boto3.client("athena", region_name=region)

        # Check if workgroup already exists
        try:
            athena_client.get_work_group(WorkGroup=workgroup_name)
            print(f"✅ Workgroup '{workgroup_name}' already exists")
            return True
        except ClientError as e:
            if e.response["Error"]["Code"] != "InvalidRequestException":
                raise
            # Workgroup doesn't exist, continue to create it

        # Create workgroup configuration
        workgroup_config = {
            "ResultConfiguration": {
                "OutputLocation": f"s3://{query_results_bucket}/",
                "EncryptionConfiguration": {"EncryptionOption": "SSE_S3"},
            },
            "EnforceWorkGroupConfiguration": True,
            "PublishCloudWatchMetrics": True,
        }

        # Create the workgroup
        athena_client.create_work_group(
            Name=workgroup_name,
            Description="Workgroup for FAERS adverse event data queries",
            Configuration=workgroup_config,
        )

        print(f"✅ Successfully created Athena workgroup: {workgroup_name}")
        print(f"   - Query results location: s3://{query_results_bucket}/")
        print("   - Encryption: SSE-S3")
        print("   - CloudWatch metrics: Enabled")

        return True

    except Exception as e:
        print(f"❌ Error creating Athena workgroup: {str(e)}")
        return False


def delete_athena_workgroup(region: str, workgroup_name: str) -> bool:
    """
    Delete Athena workgroup (for cleanup)

    Args:
        region: AWS region
        workgroup_name: Name of the workgroup to delete

    Returns:
        True if successful, False otherwise
    """

    try:
        athena_client = boto3.client("athena", region_name=region)

        # Check if workgroup exists
        try:
            athena_client.get_work_group(WorkGroup=workgroup_name)
        except ClientError as e:
            if e.response["Error"]["Code"] == "InvalidRequestException":
                print(
                    f"✅ Workgroup '{workgroup_name}' does not exist, nothing to delete"
                )
                return True
            raise

        # Delete the workgroup
        athena_client.delete_work_group(
            WorkGroup=workgroup_name, RecursiveDeleteOption=True
        )

        print(f"✅ Successfully deleted Athena workgroup: {workgroup_name}")
        return True

    except Exception as e:
        print(f"❌ Error deleting Athena workgroup: {str(e)}")
        return False


def get_stack_outputs(region: str, stack_name: str) -> dict:
    """
    Get CDK stack outputs to automatically determine bucket names

    Args:
        region: AWS region
        stack_name: CDK stack name

    Returns:
        Dictionary of stack outputs
    """

    try:
        cloudformation = boto3.client("cloudformation", region_name=region)

        response = cloudformation.describe_stacks(StackName=stack_name)

        if not response["Stacks"]:
            raise ValueError(f"Stack '{stack_name}' not found")

        stack = response["Stacks"][0]
        outputs = {}

        for output in stack.get("Outputs", []):
            outputs[output["OutputKey"]] = output["OutputValue"]

        return outputs

    except Exception as e:
        print(f"⚠️  Could not retrieve stack outputs: {str(e)}")
        return {}


def main():
    parser = argparse.ArgumentParser(
        description="Setup Athena workgroup for FAERS queries"
    )
    parser.add_argument(
        "--region", default="us-east-1", help="AWS region (default: us-east-1)"
    )
    parser.add_argument(
        "--workgroup-name",
        default="faers-queries",
        help="Athena workgroup name (default: faers-queries)",
    )
    parser.add_argument(
        "--query-results-bucket", help="S3 bucket name for Athena query results"
    )
    parser.add_argument(
        "--stack-name", help="CDK stack name to auto-detect bucket names"
    )
    parser.add_argument(
        "--delete",
        action="store_true",
        help="Delete the workgroup instead of creating it",
    )

    args = parser.parse_args()

    # Auto-detect bucket name from stack outputs if not provided
    query_results_bucket = args.query_results_bucket

    if not query_results_bucket and args.stack_name:
        print(f"🔍 Looking up stack outputs for '{args.stack_name}'...")
        stack_outputs = get_stack_outputs(args.region, args.stack_name)

        # Look for FAERS query results bucket in outputs
        for key, value in stack_outputs.items():
            if (
                "faers" in key.lower()
                and "query" in key.lower()
                and "bucket" in key.lower()
            ):
                query_results_bucket = value
                print(f"✅ Found query results bucket: {query_results_bucket}")
                break

    if not query_results_bucket and not args.delete:
        print(
            "❌ Error: --query-results-bucket is required (or use --stack-name for auto-detection)"
        )
        sys.exit(1)

    print(f"🚀 {'Deleting' if args.delete else 'Creating'} Athena workgroup...")
    print(f"   Region: {args.region}")
    print(f"   Workgroup: {args.workgroup_name}")
    if not args.delete:
        print(f"   Query results bucket: {query_results_bucket}")

    if args.delete:
        success = delete_athena_workgroup(args.region, args.workgroup_name)
    else:
        success = create_athena_workgroup(
            args.region, args.workgroup_name, query_results_bucket
        )

    if success:
        print("🎉 Operation completed successfully!")
        sys.exit(0)
    else:
        print("💥 Operation failed!")
        sys.exit(1)


if __name__ == "__main__":
    main()
