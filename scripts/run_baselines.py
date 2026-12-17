import pathlib

import pandas as pd

from src.models.backtest import run_backtest
from src.models.baselines import Last24hAverage, SeasonalNaive

DATA_DIR = pathlib.Path(__file__).resolve().parents[1] / "data" / "curated_hourly"
OUTPUT_PATH = pathlib.Path(__file__).resolve().parents[1] / "docs" / "baseline_results.csv"


def main() -> None:
    curated_hourly = pd.read_parquet(DATA_DIR)
    baselines = [("seasonal_naive", SeasonalNaive()), ("last_24h", Last24hAverage())]

    results_by_model = []
    for name, model in baselines:
        backtest_results = run_backtest(curated_hourly, model, name)
        results_by_model.append(backtest_results)

    baseline_results = pd.concat(results_by_model, ignore_index=True)
    baseline_results.to_csv(OUTPUT_PATH, index=False)
    print(baseline_results)


if __name__ == "__main__":
    main()
