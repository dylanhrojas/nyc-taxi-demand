import pathlib

import pandas as pd

from src.features.builder import build_features
from src.models.backtest import TEST_MONTHS, split_fold
from src.models.lightgbm_model import DEFAULT_FEATURES, TUNED_PARAMS, LightGBMForecaster
from src.models.metrics import mae, wape

DATA_DIR = pathlib.Path(__file__).resolve().parents[1] / "data" / "curated_hourly"


def main() -> None:
    """Compare LightGBM with and without the `month` feature on each test month.

    Diagnostic only. It prints the MAE and WAPE of both variants per fold and the
    gain importance of each feature in the variant with `month`.
    """
    curated_hourly = (
        pd.read_parquet(DATA_DIR).sort_values(["zone_id", "hour_ts"]).reset_index(drop=True)
    )
    data = build_features(curated_hourly)
    variants = {
        "with_month": DEFAULT_FEATURES,
        "no_month": [f for f in DEFAULT_FEATURES if f != "month"],
    }
    rows, importances = [], []
    for test_month in TEST_MONTHS:
        train, test = split_fold(data, test_month)
        for name, features in variants.items():
            model = LightGBMForecaster(params=TUNED_PARAMS, features=features).fit(train)
            predictions = model.predict(test.drop(columns="pickups"))
            rows.append(
                (
                    test_month,
                    name,
                    mae(test["pickups"], predictions),
                    wape(test["pickups"], predictions),
                )
            )
            if name == "with_month":
                gain = model.model.booster_.feature_importance(importance_type="gain")
                importance = pd.Series(gain, index=model.model.booster_.feature_name())
                importances.append((importance / importance.sum()).rename(test_month))
    results = pd.DataFrame(rows, columns=["fold", "variant", "mae", "wape"])
    print(results.pivot(index="fold", columns="variant", values="mae").round(2))
    print(results.pivot(index="fold", columns="variant", values="wape").round(4))
    print((pd.concat(importances, axis=1) * 100).round(1).sort_values("2025-12", ascending=False))


if __name__ == "__main__":
    main()
