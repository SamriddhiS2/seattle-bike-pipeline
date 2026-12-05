# Seattle Bike Traffic Pipeline

An event-driven, serverless data pipeline on AWS that turns the raw
[Fremont Bridge bicycle & scooter counter](https://data.seattle.gov/Transportation/Fremont-Bridge-Bicycle-Counter/65db-xm6k)
export into a clean, queryable data lake. Hourly sensor counts go in, and a
partitioned, catalogued daily table comes out that you can query in SQL.

## Architecture

```mermaid
flowchart LR
    A[Raw CSV upload] --> B[(S3 raw bucket)]
    B -- ObjectCreated event --> C[Lambda: Python + Pandas ETL]
    C --> D[(S3 processed bucket<br/>Parquet, partitioned by year)]
    C --> E[Glue Data Catalog<br/>bike_analytics.daily_counts]
    E --> F[Athena SQL]
    D --> F
```

| Layer | Service | What it does |
|---|---|---|
| Ingest | **S3** | Raw CSV lands in the raw bucket |
| Compute | **Lambda** (Python 3.12, AWS SDK for pandas layer) | Triggered on upload; cleans, validates, aggregates |
| Storage | **S3 + Parquet** | Columnar, year-partitioned output |
| Catalog | **Glue Data Catalog** | Table schema registered automatically on each run |
| Query | **Athena** | Serverless SQL over the data lake |
| Infra | **AWS SAM / CloudFormation** | Entire stack defined as code |
| Ops | **CloudWatch Logs** | Structured JSON run metrics per invocation |

## What the ETL does

- Normalizes column names and parses both date formats the city has used
- Drops unparseable timestamps and duplicate hourly readings
- Aggregates hourly counts to daily totals
- **Drops incomplete days** (fewer than 20 hourly readings) so sensor outages don't show up as fake ridership drops
- Writes idempotently: re-uploading a file overwrites each year's partition and never duplicates it
- Logs a JSON summary (`rows_in`, `bad_dates_dropped`, `duplicates_dropped`, `days_out`) to CloudWatch

The transform logic (`src/etl/transform.py`) is pure pandas with no AWS
dependencies, so it is fully unit tested locally.

## Results

- Processed **122,675 hourly records** into **5,110 complete daily rows** (Oct 2012 – Sep 2026); validation found 0 bad timestamps, 0 duplicates, and 1 incomplete day
- **COVID impact and recovery** (Jan–Sep averages, so seasons are comparable): ridership fell 37% from 2019 (3,430/day) to 2021 (2,161/day), then rose to 3,697/day in 2026, 8% above pre-pandemic levels. The dataset now counts bikes and scooters, so part of the recent growth may reflect scooter adoption.
- **Commuter-driven:** since 2022, weekdays average ~1.5x weekend ridership (2,977 vs 1,993)
- **Data-quality finding:** the east-sidewalk share held at 34–37% for years, then jumped to ~72% in July 2025 and stayed there, while total counts showed no matching jump. This points to a change in how the counter assigns direction. Totals remain reliable; directional columns after June 2025 should not be compared with earlier data.

<table>
  <tr>
    <td align="center">
      <img src="docs/athena-recovery.png" alt="Ridership recovery" height="360"><br>
      <sub><b>Recovery:</b> Jan–Sep average daily riders by year. 2021 dipped 37% below 2019; 2026 is 8% above it.</sub>
    </td>
    <td align="center">
      <img src="docs/athena-sensor-change.png" alt="Sensor change" height="360"><br>
      <sub><b>Sensor change:</b> east-sidewalk share by month. It jumps from ~37% to ~72% in July 2025.</sub>
    </td>
  </tr>
</table>

Queries: [`sql/queries.sql`](sql/queries.sql)

## Run it yourself

Prerequisites: AWS CLI v2, AWS SAM CLI, Python 3.12.

```bash
# test locally
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
pytest

# deploy (asks for the AWSSDKPandas-Python312 layer ARN for your region)
sam build && sam deploy --guided

# load data -> triggers the pipeline
./scripts/download_data.sh
./scripts/upload_raw.sh
```

Then open Athena, choose workgroup `bike-pipeline-wg`, database `bike_analytics`, and run the queries.

## Next: ridership forecasting (in progress)

A model that predicts daily ridership from the weather forecast and calendar effects, served from a scheduled Lambda.

## Project structure

```
src/etl/        Lambda: transform.py (pure logic), storage.py (S3/Glue I/O), app.py (handler)
sql/            Athena analysis queries
tests/          pytest unit tests
scripts/        data download / upload helpers
template.yaml   AWS SAM infrastructure as code
```
