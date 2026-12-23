# Results: baselines vs LightGBM

Rolling-origin backtest with an expanding window: for each test month
(Sep to Dec 2025), the model is trained on all data before that month.
Never a random split.

## MAE

| model | 2025-09 | 2025-10 | 2025-11 | 2025-12 | overall |
|---|---|---|---|---|---|
| seasonal_naive | 33.41 | 27.54 | 35.93 | 50.26 | 36.82 |
| last_24h | 97.86 | 102.04 | 99.60 | 93.92 | 98.35 |
| lightgbm_default | 27.97 | 23.13 | 27.88 | 31.64 | 27.65 |
| lightgbm | 27.74 | 21.41 | 26.04 | 28.43 | 25.89 |

## WAPE

| model | 2025-09 | 2025-10 | 2025-11 | 2025-12 | overall |
|---|---|---|---|---|---|
| seasonal_naive | 19.9% | 15.9% | 21.4% | 30.5% | 21.9% |
| last_24h | 58.3% | 58.9% | 59.3% | 57.1% | 58.4% |
| lightgbm_default | 16.7% | 13.3% | 16.6% | 19.2% | 16.4% |
| lightgbm | 16.5% | 12.4% | 15.5% | 17.3% | 15.4% |

## Improvement of LightGBM over seasonal naive (MAE)

| comparison | 2025-09 | 2025-10 | 2025-11 | 2025-12 | overall |
|---|---|---|---|---|---|
| lightgbm vs seasonal_naive | 17.0% | 22.2% | 27.5% | 43.4% | 29.7% |

## LightGBM parameters

Chosen on validation folds (Jun to Aug 2025, before any test month), not on the test months:

- `objective`: l1
- `learning_rate`: 0.1
- `n_estimators`: 500
- `num_leaves`: 63
- `min_child_samples`: 100
- `subsample`: 0.8
- `subsample_freq`: 1
- `colsample_bytree`: 0.8
- `random_state`: 42
- `verbose`: -1
- `n_jobs`: -1

`lightgbm_default` uses the default parameters, for reference.

## Traceability

- Run: `20261223T182602Z`
- Record: `s3://<bucket>/model_runs/lightgbm/20261223T182602Z.json`
