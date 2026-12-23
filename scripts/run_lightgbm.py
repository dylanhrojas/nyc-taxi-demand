import argparse
import json
import os
import pathlib
import subprocess
import sys
import time

import pandas as pd

from src.features.builder import build_features
from src.models.backtest import run_backtest
from src.models.lightgbm_model import TUNED_PARAMS, LightGBMForecaster
from src.models.run_log import build_run_record, upload_run_record

DATA_DIR = pathlib.Path(__file__).resolve().parents[1] / "data" / "curated_hourly"
OUTPUT_PATH = pathlib.Path(__file__).resolve().parents[1] / "docs" / "lightgbm_results.csv"
RUNS_DIR = pathlib.Path(__file__).resolve().parents[1] / "data" / "model_runs"


def parse_args() -> argparse.Namespace:
    """Read the command line options of the script.

    Returns:
        argparse.Namespace: parsed options. `no_upload` is True when the run
        record must be saved locally instead of uploaded to S3.
    """
    parser = argparse.ArgumentParser(description="Upload flag")
    parser.add_argument(
        "--no-upload", action="store_true", help="Decide if just save to local instead of S3"
    )
    return parser.parse_args()


def get_git_commit() -> str:
    """Return the short hash of the current git commit.

    Only changes to tracked files count: if any exist, `-dirty` is added
    to the hash.

    Returns:
        str: short commit hash, for example `abc1234` or `abc1234-dirty`.
    """
    commit = subprocess.run(
        ["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, check=True
    ).stdout.strip()

    changes = subprocess.run(
        ["git", "status", "--porcelain", "--untracked-files=no"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout

    if changes.strip():
        commit += "-dirty"

    return commit


def main() -> None:
    args = parse_args()
    curated_hourly = (
        pd.read_parquet(DATA_DIR).sort_values(by=["zone_id", "hour_ts"]).reset_index(drop=True)
    )
    data = build_features(curated_hourly)
    model = LightGBMForecaster(params=TUNED_PARAMS)
    start = time.perf_counter()
    lightgbm_results = run_backtest(data, model, "lightgbm")
    backtest_time = time.perf_counter() - start
    print(f"backtest time: {backtest_time:.2f}s")
    lightgbm_results.to_csv(OUTPUT_PATH, index=False)
    print(lightgbm_results)

    record = build_run_record(model, lightgbm_results, data, backtest_time, get_git_commit())

    if args.no_upload:
        output_json = RUNS_DIR / record["model_name"] / f"{record['run_id']}.json"
        output_json.parent.mkdir(parents=True, exist_ok=True)

        output_json.write_text(json.dumps(record, indent=2), encoding="utf-8")
        print(output_json)
    else:
        bucket = os.environ.get("TAXI_BUCKET")
        if not bucket:
            sys.exit("Missing TAXI_BUCKET. Run with: uv run --env-file .env python ...")
        key = upload_run_record(record, bucket)
        print(key)


if __name__ == "__main__":
    main()
