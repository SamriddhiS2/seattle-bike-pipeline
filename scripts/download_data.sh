#!/usr/bin/env bash
# Download the Fremont Bridge counter export from data.seattle.gov.
set -euo pipefail

mkdir -p data
curl -L -o data/fremont_raw.csv \
  "https://data.seattle.gov/api/views/65db-xm6k/rows.csv?accessType=DOWNLOAD"

echo "Saved data/fremont_raw.csv ($(wc -l < data/fremont_raw.csv) lines)"
head -3 data/fremont_raw.csv
