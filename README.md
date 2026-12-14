# NYC Taxi Demand Forecasting on AWS

[![CI](https://github.com/dylanhrojas/nyc-taxi-demand/actions/workflows/ci.yml/badge.svg)](https://github.com/dylanhrojas/nyc-taxi-demand/actions/workflows/ci.yml)

Hourly taxi demand forecasting for NYC's 20 busiest pickup zones, built on S3 and Athena. Work in progress.

- Data: NYC yellow-taxi trips (2025), 12 months, ~48.7M rows.
- Pipeline: S3 -> External table on Athena -> Cleaning and aggregation by hour -> Parquet in `curated/`.
- Infrastructure: Terraform (S3 bucket, Athena workgroup with a per-query scan limit).
- Results: 175,200 rows (20 zones x 8,760 hours), with hours with no trips filled with zero.
- Data Quality: Cleaning rules (date range, duration, fare and distance caps) remove 0.013% of rows.
See [cleaning rules](docs/sql_checks.md).
- Findings:
    - 18:00 is the most common peak hour (10 of 20 zones)
    - Weekend demand is higher from 23:00 to 04:00
    - Weekday demand is higher from 05:00 to 22:00
    - JFK has more pickups than LaGuardia in 21 of 24 hours; LaGuardia leads only from 09:00 to 11:00
    - LaGuardia is the most volatile zone (avg CV 0.74), followed by East Village (0.59) and West Village (0.53)
    - Times Sq/Theatre District is the most stable (0.34), followed by JFK (0.37)
    - May has the highest average pickups (176)
    - August has the lowest average pickups (134)
- Status: Model, API and dashboard pending

## Query Optimization

Query: trips and average fare by pickup zone for June 2025 ([sql/06_optimization.sql](sql/06_optimization.sql)).

| Format | Data scanned | Runtime (median of 3) | Cost per query (USD) |
|---|---:|---:|---:|
| CSV (uncompressed) | 5.21 GB | 1.71 s | $0.0254 |
| Parquet, unpartitioned | 130.14 MB | 1.26 s | $0.00062 |
| Parquet, partitioned by month | 11.18 MB | 0.78 s | $0.000053 |

Cost assumes $5 per TB scanned.

Takeaways:

- Partitioned Parquet scans about 480x less data than CSV.
- Partitioning by month cuts data scanned by 91% compared with unpartitioned Parquet.
- Median runtime drops from 1.71 s (CSV) to 0.78 s (partitioned Parquet), a smaller gain than in data scanned.

## Running the SQL

The SQL files use `<BUCKET>` as a placeholder for the S3 bucket name created by Terraform
(`nyc-taxi-demand-<account_id>`). Replace it before running the queries in Athena.

## Data source

See [data sources](docs/data_sources.md).
