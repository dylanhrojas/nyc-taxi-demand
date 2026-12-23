import pathlib
import time

import pandas as pd

from src.features.builder import build_features
from src.models.backtest import run_backtest
from src.models.lightgbm_model import TUNED_PARAMS, LightGBMForecaster

DATA_DIR = pathlib.Path(__file__).resolve().parents[1] / "data" / "curated_hourly"
OUTPUT_PATH = pathlib.Path(__file__).resolve().parents[1] / "docs" / "lightgbm_results.csv"


def main() -> None:
    curated_hourly = (
        pd.read_parquet(DATA_DIR).sort_values(by=["zone_id", "hour_ts"]).reset_index(drop=True)
    )
    data = build_features(curated_hourly)
    model = LightGBMForecaster(params=TUNED_PARAMS)
    start = time.perf_counter()
    lightgbm_results = run_backtest(data, model, "lightgbm")
    print(f"backtest time: {(time.perf_counter() - start):.2f}s")
    lightgbm_results.to_csv(OUTPUT_PATH, index=False)
    print(lightgbm_results)


if __name__ == "__main__":
    main()
