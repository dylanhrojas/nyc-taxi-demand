import pathlib

import pandas as pd

from src.models.lightgbm_model import TUNED_PARAMS, LightGBMForecaster
from src.models.results_table import build_metric_table, improvement_vs, to_markdown

DOCS_DIR = pathlib.Path(__file__).resolve().parents[1] / "docs"
BASELINES_PATH = DOCS_DIR / "baseline_results.csv"
LIGHTGBM_PATH = DOCS_DIR / "lightgbm_results.csv"
LIGHTGBM_DEFAULT_PATH = DOCS_DIR / "lightgbm_default_results.csv"
OUTPUT_PATH = DOCS_DIR / "results_table.md"
RUN_ID = "20261223T182602Z"


def main() -> None:
    baselines = pd.read_csv(BASELINES_PATH)
    lightgbm = pd.read_csv(LIGHTGBM_PATH)
    lightgbm_default = pd.read_csv(LIGHTGBM_DEFAULT_PATH)
    lightgbm_default["model"] = "lightgbm_default"

    results = pd.concat([baselines, lightgbm, lightgbm_default], ignore_index=True)

    mae_table = build_metric_table(results, "mae")
    wape_table = build_metric_table(results, "wape")
    improvement = (
        improvement_vs(mae_table, "lightgbm", "seasonal_naive")
        .to_frame()
        .T.rename_axis("comparison")
    )

    params = LightGBMForecaster(params=TUNED_PARAMS).params
    params_text = "\n".join(f"- `{name}`: {value}" for name, value in params.items())

    text = f"""# Results: baselines vs LightGBM

Rolling-origin backtest with an expanding window: for each test month
(Sep to Dec 2025), the model is trained on all data before that month.
Never a random split.

## MAE

{to_markdown(mae_table, "{:.2f}")}

## WAPE

{to_markdown(wape_table, "{:.1%}")}

## Improvement of LightGBM over seasonal naive (MAE)

{to_markdown(improvement, "{:.1f}%")}

## LightGBM parameters

Chosen on validation folds (Jun to Aug 2025, before any test month), not on the test months:

{params_text}

`lightgbm_default` uses the default parameters, for reference.

## Traceability

- Run: `{RUN_ID}`
- Record: `s3://<bucket>/model_runs/lightgbm/{RUN_ID}.json`
"""

    OUTPUT_PATH.write_text(text, encoding="utf-8")
    print(OUTPUT_PATH)


if __name__ == "__main__":
    main()
