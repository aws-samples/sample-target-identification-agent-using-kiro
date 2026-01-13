#!/bin/bash
#
# Setup script for Athena workgroup after CDK deployment
#
# Usage:
#   ./scripts/setup-athena.sh [REGION] [STACK_NAME]
#
# Examples:
#   ./scripts/setup-athena.sh us-east-1 riv-target-id-dev-backend
#   ./scripts/setup-athena.sh us-west-2 riv-target-id-prod-backend
#

set -e

REGION=${1:-us-east-1}
STACK_NAME=${2:-""}

echo "🔧 Setting up Athena workgroup for FAERS queries..."
echo "   Region: $REGION"

if [ -n "$STACK_NAME" ]; then
    echo "   Stack: $STACK_NAME"
    echo ""
    python3 scripts/setup-athena-workgroup.py \
        --region "$REGION" \
        --stack-name "$STACK_NAME"
else
    echo ""
    echo "⚠️  No stack name provided. You'll need to specify the query results bucket manually."
    echo "   Usage: python3 scripts/setup-athena-workgroup.py --region $REGION --query-results-bucket BUCKET_NAME"
    echo ""
    echo "   Or provide stack name: $0 $REGION YOUR_STACK_NAME"
fi