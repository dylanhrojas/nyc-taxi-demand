import json
from datetime import UTC, datetime

import boto3
import pandas as pd

from src.models.lightgbm_model import LightGBMForecaster


def build_run_record(
    model: LightGBMForecaster,
    results: pd.DataFrame,
    data: pd.DataFrame,
    backtest_seconds: float,
    git_commit: str,
    created_at: datetime | None = None,
) -> dict:
    """Build the JSON-serializable record of one backtest run.

    Args:
        model (LightGBMForecaster): model used in the run. Only `params` and
            `features` are read, so it does not need to be fitted.
        results (pd.DataFrame): output of `run_backtest`, with `model`, `test_month`,
            `mae` and `wape`, including the `overall` row.
        data (pd.DataFrame): table used in the backtest, with `hour_ts`.
        backtest_seconds (float): time the backtest took.
        git_commit (str): short hash of the code that produced the run.
        created_at (datetime | None, optional): run time. If None, the current time
            in UTC is used.

    Returns:
        dict: `run_id`, `created_at`, `model_name`, `git_commit`, `params`,
        `features`, `data` (range of `hour_ts` and row count), `test_months`
        (without `overall`), `metrics` (`mae` and `wape` by month and
        overall) and `backtest_seconds`.
    """
    if created_at is None:
        created_at = datetime.now(UTC)

    metrics = results.set_index("test_month")[["mae", "wape"]].to_dict("index")

    return {
        "run_id": created_at.strftime("%Y%m%dT%H%M%SZ"),
        "created_at": created_at.isoformat(),
        "model_name": results["model"].iloc[0],
        "git_commit": git_commit,
        "params": model.params.copy(),
        "features": model.features.copy(),
        "data": {
            "hour_ts_min": data["hour_ts"].min().isoformat(),
            "hour_ts_max": data["hour_ts"].max().isoformat(),
            "rows": len(data),
        },
        "test_months": results.loc[results["test_month"] != "overall", "test_month"].tolist(),
        "metrics": metrics,
        "backtest_seconds": backtest_seconds,
    }


def upload_run_record(record: dict, bucket: str, client: object | None = None) -> str:
    """Upload the JSON record of one run to S3 and return its key.

    The key is `model_runs/<model_name>/<run_id>.json`. An existing object
    with the same key is overwritten.

    Args:
        record (dict): output of `build_run_record`.
        bucket (str): name of the S3 bucket.
        client (object | None, optional): S3 client with `put_object`. If None,
            a boto3 client is created, so tests can pass a fake one.

    Raises:
        ValueError: if `bucket` is empty.

    Returns:
        str: key of the uploaded object.
    """
    if not bucket.strip():
        raise ValueError("bucket is empty")

    if client is None:
        client = boto3.client("s3")

    key = f"model_runs/{record['model_name']}/{record['run_id']}.json"
    body = json.dumps(record, indent=2).encode("utf-8")
    client.put_object(Body=body, Bucket=bucket, Key=key, ContentType="application/json")

    return key
