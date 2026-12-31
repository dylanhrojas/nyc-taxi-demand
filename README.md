# NYC Taxi Demand Forecasting on AWS

[![CI](https://github.com/dylanhrojas/nyc-taxi-demand/actions/workflows/ci.yml/badge.svg)](https://github.com/dylanhrojas/nyc-taxi-demand/actions/workflows/ci.yml)

Hourly taxi demand forecasting for NYC's 20 busiest pickup zones, built on S3 and Athena, with a LightGBM forecast model. Work in progress.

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
- Status: Model trained and backtested; API runs locally (see [Running the API locally](#running-the-api-locally)); dashboard pending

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

## How the model is validated

A random split is not used. It would place hours next to each test hour in the training set, so the model could interpolate instead of forecast and the error would look better than it really is.

### Forecasting rules and folds

Forecast horizon: 24h with origin at 00:00. Data only before origin.
No lags lower than 24h. Moving averages must also finish before origin.

| Fold | Training            | Test      |
|------|---------------------|-----------|
| 1    | January – August    | September |
| 2    | January – September | October   |
| 3    | January – October   | November  |
| 4    | January – November  | December  |

### Chosen parameters

Chosen on Jun to Aug validation folds, not on the test months. Full list in [docs/results_table.md](docs/results_table.md).

- `objective`: l1
- `learning_rate`: 0.1
- `n_estimators`: 500
- `num_leaves`: 63
- `min_child_samples`: 100
- `subsample`: 0.8
- `subsample_freq`: 1
- `colsample_bytree`: 0.8

### Features

- `zone_rank` is excluded because it uses same-hour `pickups`, which is the target.
- A test checks that changing `pickups` after the forecast origin does not change any feature ([test_features.py](tests/test_features.py)).

### Limitations

- `lag_168h` carries the previous week into the forecast, so error rises on days that follow a holiday week (Dec 4, 5 and 6).
- One year of data: Thanksgiving and Christmas only appear in test months, and the September fold never saw `month=9`. Without `month` the September MAE drops 16%; this was a diagnostic only and the model was not changed.
- Only US federal holidays, no weather or events. Sep 4 and Sep 6 have no calendar explanation and their cause was not identified. Both were underpredicted.

### Time zone and DST

`hour_ts` is New York local wall-clock time, with no time zone. Every zone has exactly 24 rows per day.
Two DST hours are anomalous (all zones summed): 2025-03-09 02:00 does not exist (0 `pickups`), and 2025-11-02 01:00 happens twice and both are added up.
Lags count rows, not clock time, so they are off by one hour around these days. The two rows are kept as they are: 2 days out of 365.

For details, see [docs/forecasting.md](docs/forecasting.md).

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

## Running the API locally

A minimal FastAPI app serves the forecast of one day for one zone. It only runs locally.

`data/` is not in the repository, so the history and the model must be created first.
Run every command from the repository root.

1. Install the dependencies: `uv sync`.
2. Create a `.env` file with `TAXI_BUCKET=<BUCKET>` and AWS credentials that can read it.
3. Download the hourly history from S3 into `data/curated_hourly/`:

   ```bash
   uv run --env-file .env python -m scripts.export_curated_hourly
   ```

4. Train the final model and save it locally, without uploading it to S3 (it is written to
   `data/models/lightgbm/latest`):

   ```bash
   uv run python -m scripts.train_final --no-upload
   ```

5. Start the API:

   ```bash
   uv run uvicorn src.api.main:app
   ```

The interactive documentation is at <http://127.0.0.1:8000/docs>. `GET /health` returns
`{"status": "ok"}`.

### Example: `POST /forecast`

```bash
curl -s -X POST http://127.0.0.1:8000/forecast \
  -H "Content-Type: application/json" \
  -d '{"zone_id": 237, "date": "2025-10-15"}'
```

Response (24 hourly points; most are omitted here and `pickups` is rounded to one decimal):

```json
{
  "zone_id": 237,
  "date": "2025-10-15",
  "model_version": "20261229T174128Z",
  "forecast": [
    {"hour_ts": "2025-10-15T00:00:00", "pickups": 50.6},
    {"hour_ts": "2025-10-15T01:00:00", "pickups": 15.6},
    {"hour_ts": "2025-10-15T02:00:00", "pickups": 5.6},
    "...",
    {"hour_ts": "2025-10-15T18:00:00", "pickups": 599.8},
    "...",
    {"hour_ts": "2025-10-15T23:00:00", "pickups": 145.0}
  ]
}
```

How it works:

- The forecast origin is 00:00 of `date` and it covers the 24 hours of that day.
- It only uses the 168 hours before the origin, even when the requested day is already in
  the data, so the real pickups of that day are never used.
- `zone_id` must be one of the 20 modeled zones ([docs/top_zones.md](docs/top_zones.md)).
- With the 2025 history, valid dates go from 2025-01-08 to 2026-01-01. Outside that range
  there are no 168 consecutive hours before the origin.

| Status | When |
|---|---|
| 200 | valid request |
| 404 | `zone_id` is not one of the modeled zones |
| 422 | `date` is out of range (not enough history), or the body is invalid (wrong date format, missing or extra fields) |

## Running the SQL

The SQL files use `<BUCKET>` as a placeholder for the S3 bucket name created by Terraform
(`nyc-taxi-demand-<account_id>`). Replace it before running the queries in Athena.

## Data source

See [data sources](docs/data_sources.md).
