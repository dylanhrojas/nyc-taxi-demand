import pathlib

import pandas as pd

from src.features.builder import build_features
from src.models.analysis import collect_predictions
from src.models.baselines import Last24hAverage, SeasonalNaive
from src.models.lightgbm_model import TUNED_PARAMS, LightGBMForecaster

DATA_DIR = pathlib.Path(__file__).resolve().parents[1] / "data" / "curated_hourly"
OUTPUT_PATH = (
    pathlib.Path(__file__).resolve().parents[1] / "data" / "analysis" / "predictions.parquet"
)


def main() -> None:
    curated_hourly = (
        pd.read_parquet(DATA_DIR).sort_values(by=["zone_id", "hour_ts"]).reset_index(drop=True)
    )
    data = build_features(curated_hourly)
    models = {
        "seasonal_naive": SeasonalNaive(),
        "last_24h": Last24hAverage(),
        "lightgbm": LightGBMForecaster(params=TUNED_PARAMS),
    }
    predictions = collect_predictions(data, models)
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    predictions.to_parquet(OUTPUT_PATH, index=False)
    print(OUTPUT_PATH)
    print(len(predictions))


if __name__ == "__main__":
    main()
