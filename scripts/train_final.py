import argparse
import os
import pathlib
import subprocess
import sys
import time

import pandas as pd

from src.features.builder import build_features
from src.models.lightgbm_model import DEFAULT_FEATURES, TUNED_PARAMS, LightGBMForecaster
from src.models.model_artifact import build_artifact_metadata, save_artifact_local, upload_artifact

DATA_DIR = pathlib.Path(__file__).resolve().parents[1] / "data" / "curated_hourly"
RESULTS_PATH = pathlib.Path(__file__).resolve().parents[1] / "docs" / "lightgbm_results.csv"
LOCAL_ROOT = pathlib.Path(__file__).resolve().parents[1] / "data"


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
    model = LightGBMForecaster(params=TUNED_PARAMS, features=DEFAULT_FEATURES)
    start = time.perf_counter()
    model.fit(data)
    fitting_time = time.perf_counter() - start
    print(f"fitting time: {fitting_time:.2f}s")
    results = pd.read_csv(RESULTS_PATH)
    lightgbm_results = results[results["model"] == "lightgbm"]

    if lightgbm_results.empty or "overall" not in lightgbm_results["test_month"].values:
        sys.exit(f"No lightgbm results with an overall row in {RESULTS_PATH}")

    metrics = lightgbm_results.set_index("test_month")[["mae", "wape"]].to_dict("index")
    metadata = build_artifact_metadata(model, data, metrics, get_git_commit())

    if args.no_upload:
        folders = save_artifact_local(model, metadata, LOCAL_ROOT)
        print(folders)
    else:
        bucket = os.environ.get("TAXI_BUCKET")
        if not bucket:
            sys.exit("Missing TAXI_BUCKET. Run with: uv run --env-file .env python ...")
        keys = upload_artifact(model, metadata, bucket)
        print(keys)


if __name__ == "__main__":
    main()
