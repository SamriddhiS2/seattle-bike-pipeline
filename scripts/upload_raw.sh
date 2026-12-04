#!/usr/bin/env bash
# Upload the raw CSV to S3, which triggers the ETL Lambda.
# Usage: ./scripts/upload_raw.sh [stack-name]
set -euo pipefail

STACK="${1:-bike-pipeline}"
RAW_BUCKET=$(aws cloudformation describe-stacks --stack-name "$STACK" \
  --query "Stacks[0].Outputs[?OutputKey=='RawBucketName'].OutputValue" --output text)

aws s3 cp data/fremont_raw.csv "s3://${RAW_BUCKET}/uploads/fremont_raw.csv"
echo "Uploaded to s3://${RAW_BUCKET}/uploads/. Tail logs with:"
echo "  sam logs --stack-name ${STACK} --name EtlFunction --tail"
