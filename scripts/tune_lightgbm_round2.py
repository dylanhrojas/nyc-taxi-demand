import itertools
import pathlib
import time

import pandas as pd

from src.features.builder import build_features
from src.models.backtest import run_backtest
from src.models.baselines import SeasonalNaive
from src.models.lightgbm_model import DEFAULT_FEATURES, LightGBMForecaster

DATA_DIR = pathlib.Path(__file__).resolve().parents[1] / "data" / "curated_hourly"
OUTPUT_DIR = pathlib.Path(__file__).resolve().parents[1] / "docs"
VALIDATION_MONTHS = ("2025-06", "2025-07", "2025-08")
CUTOFF = "2025-09-01"
SEARCH_SPACE = {
    "num_leaves": [63, 127, 255],
    "learning_rate": [0.05, 0.1],
    "min_child_samples": [100],
    "objective": ["l1"],
}
USE_MONTH = [True, False]


def main() -> None:
    curated_hourly = (
        pd.read_parquet(DATA_DIR).sort_values(by=["zone_id", "hour_ts"]).reset_index(drop=True)
    )
    data = build_features(curated_hourly)
    data = data[data["hour_ts"] < CUTOFF]

    dict_params = [
        dict(zip(SEARCH_SPACE, values, strict=True))
        for values in itertools.product(*SEARCH_SPACE.values())
    ]

    models = [
        ("lgbm_default", LightGBMForecaster()),
        (
            "lgbm_no_month",
            LightGBMForecaster(features=[f for f in DEFAULT_FEATURES if f != "month"]),
        ),
        ("seasonal_naive", SeasonalNaive()),
    ]

    results_by_reference = []
    for name, model in models:
        backtest_results = run_backtest(data, model, name, test_months=VALIDATION_MONTHS)
        by_month = backtest_results.set_index("test_month")
        row = {
            "model": backtest_results["model"].iloc[0],
            **{f"mae_{m[-2:]}": by_month.loc[m, "mae"] for m in VALIDATION_MONTHS},
            "mae_overall": by_month.loc["overall", "mae"],
            "wape_overall": by_month.loc["overall", "wape"],
        }

        results_by_reference.append(row)

    reference_results = pd.DataFrame(results_by_reference).sort_values(by="mae_overall")
    reference_results.to_csv(OUTPUT_DIR / "tuning_references_2.csv", index=False)
    print(reference_results.head())

    results_by_trial = []
    for i, params in enumerate(dict_params):
        for use_month in USE_MONTH:
            if use_month:
                trial = LightGBMForecaster(params=params)
            else:
                trial = LightGBMForecaster(
                    params=params, features=[f for f in DEFAULT_FEATURES if f != "month"]
                )

            start = time.perf_counter()
            backtest_results = run_backtest(
                data, trial, f"trial_{i:02d}", test_months=VALIDATION_MONTHS
            )
            backtest_time = time.perf_counter() - start

            by_month = backtest_results.set_index("test_month")
            row = {
                "model": backtest_results["model"].iloc[0],
                **params,
                "use_month": use_month,
                **{f"mae_{m[-2:]}": by_month.loc[m, "mae"] for m in VALIDATION_MONTHS},
                "mae_overall": by_month.loc["overall", "mae"],
                "wape_overall": by_month.loc["overall", "wape"],
                "time": backtest_time,
            }

            results_by_trial.append(row)

    trial_results = pd.DataFrame(results_by_trial).sort_values(by="mae_overall")
    trial_results.to_csv(OUTPUT_DIR / "tuning_trials_2.csv", index=False)
    print(trial_results.head())


if __name__ == "__main__":
    main()
