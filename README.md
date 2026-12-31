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
- Status: Model trained and backtested; API and dashboard pending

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

## Forecast results

Hourly pickups per zone, forecast 24 hours ahead. LightGBM is compared with two
baselines using a rolling-origin backtest: for each test month (Sep to Dec 2025)
the model trains on all data before that month, never on a random split.
Parameters were chosen on Jun to Aug, before any test month.

MAE in pickups per zone and hour (lower is better):

| Model | Sep | Oct | Nov | Dec | Overall |
|---|---:|---:|---:|---:|---:|
| Seasonal naive (same hour last week) | 33.41 | 27.54 | 35.93 | 50.26 | 36.82 |
| Last-24h average | 97.86 | 102.04 | 99.60 | 93.92 | 98.35 |
| LightGBM | 27.74 | 21.41 | 26.04 | 28.43 | 25.89 |
| Error reduction vs seasonal naive | 17.0% | 22.2% | 27.5% | 43.4% | 29.7% |

Overall WAPE is 15.4% for LightGBM against 21.9% for seasonal naive.
Full tables (MAE, WAPE, parameters) in [docs/results_table.md](docs/results_table.md).

Error analysis by zone, hour, weekday and holiday, including where LightGBM does not beat seasonal naive, in [docs/error_analysis.md](docs/error_analysis.md).

## Running the SQL

The SQL files use `<BUCKET>` as a placeholder for the S3 bucket name created by Terraform
(`nyc-taxi-demand-<account_id>`). Replace it before running the queries in Athena.

## Data source

See [data sources](docs/data_sources.md).
