import json
from datetime import UTC, datetime
from pathlib import Path

import boto3
import lightgbm as lgb
import pandas as pd

from src.models.lightgbm_model import LightGBMForecaster

MODEL_NAME = "lightgbm"
MODEL_FILE = "model.txt"
METADATA_FILE = "metadata.json"


def build_artifact_metadata(
    model: LightGBMForecaster,
    data: pd.DataFrame,
    metrics: dict,
    git_commit: str,
    created_at: datetime | None = None,
) -> dict:
    """Build the JSON-serializable metadata of a trained model.

    Args:
        model (LightGBMForecaster): fitted model.
        data (pd.DataFrame): table used to train it, with `hour_ts`.
        metrics (dict): backtest metrics by test month and `overall`, for example
            `{"overall": {"mae": 25.89, "wape": 0.154}}`. They come from the backtest
            procedure, not from this final model, which has no test data.
        git_commit (str): short hash of the code that produced the model.
        created_at (datetime | None, optional): training time. If None, the current
            time in UTC is used.

    Raises:
        RuntimeError: if the model is not fitted.

    Returns:
        dict: `run_id`, `created_at`, `model_name`, `git_commit`, `params`, `features`,
        `zone_categories`, `data` (range of `hour_ts` and row count), `forecast`
        (horizon and origin), `backtest_metrics` and `metrics_note`.
    """
    if model.model is None or model.zone_categories is None:
        raise RuntimeError("model is not fitted, call fit first")

    if created_at is None:
        created_at = datetime.now(UTC)

    return {
        "run_id": created_at.strftime("%Y%m%dT%H%M%SZ"),
        "created_at": created_at.isoformat(),
        "model_name": MODEL_NAME,
        "git_commit": git_commit,
        "params": model.params.copy(),
        "features": model.features.copy(),
        "zone_categories": [int(zone) for zone in model.zone_categories],
        "data": {
            "hour_ts_min": data["hour_ts"].min().isoformat(),
            "hour_ts_max": data["hour_ts"].max().isoformat(),
            "rows": len(data),
        },
        "forecast": {"horizon_hours": 24, "origin": "00:00"},
        "backtest_metrics": metrics,
        "metrics_note": "Rolling-origin backtest of the procedure. The final model "
        "was trained on all data, so it has no test metrics of its own.",
    }


def _prefixes(metadata: dict) -> list[str]:
    """Return the folders where an artifact is stored: its own version and `latest`."""
    base = f"models/{metadata['model_name']}"

    return [f"{base}/{metadata['run_id']}", f"{base}/latest"]


def save_artifact_local(model: LightGBMForecaster, metadata: dict, root: Path) -> list[Path]:
    """Save the model and its metadata under `root`.

    Files go to `<root>/models/<model_name>/<run_id>/` and are copied to
    `<root>/models/<model_name>/latest/`. Existing files are overwritten.

    Args:
        model (LightGBMForecaster): fitted model.
        metadata (dict): output of `build_artifact_metadata`.
        root (Path): base folder, for example `data`.

    Returns:
        list[Path]: the folders written.
    """
    model_text = model.model.booster_.model_to_string()
    metadata_text = json.dumps(metadata, indent=2)
    folders = []

    for prefix in _prefixes(metadata):
        folder = root / prefix
        folder.mkdir(parents=True, exist_ok=True)
        (folder / MODEL_FILE).write_text(model_text, encoding="utf-8")
        (folder / METADATA_FILE).write_text(metadata_text, encoding="utf-8")
        folders.append(folder)

    return folders


def upload_artifact(
    model: LightGBMForecaster, metadata: dict, bucket: str, client: object | None = None
) -> list[str]:
    """Upload the model and its metadata to S3.

    Keys are `models/<model_name>/<run_id>/` and `models/<model_name>/latest/`,
    each with `model.txt` and `metadata.json`. Existing objects are overwritten.

    Args:
        model (LightGBMForecaster): fitted model.
        metadata (dict): output of `build_artifact_metadata`.
        bucket (str): name of the S3 bucket.
        client (object | None, optional): S3 client with `put_object`. If None,
            a boto3 client is created, so tests can pass a fake one.

    Raises:
        ValueError: if `bucket` is empty.

    Returns:
        list[str]: keys of the uploaded objects.
    """
    if not bucket.strip():
        raise ValueError("bucket is empty")

    if client is None:
        client = boto3.client("s3")

    model_body = model.model.booster_.model_to_string().encode("utf-8")
    metadata_body = json.dumps(metadata, indent=2).encode("utf-8")
    keys = []

    for prefix in _prefixes(metadata):
        for name, body, content_type in (
            (MODEL_FILE, model_body, "text/plain"),
            (METADATA_FILE, metadata_body, "application/json"),
        ):
            key = f"{prefix}/{name}"
            client.put_object(Body=body, Bucket=bucket, Key=key, ContentType=content_type)
            keys.append(key)

    return keys


def load_artifact(folder: Path) -> tuple[LightGBMForecaster, dict]:
    """Load a saved model and its metadata from a local folder.

    Args:
        folder (Path): folder with `model.txt` and `metadata.json`.

    Raises:
        FileNotFoundError: if any of the two files is missing.

    Returns:
        tuple[LightGBMForecaster, dict]: fitted forecaster ready to `predict`, and
        its metadata.
    """
    model_path = folder / MODEL_FILE
    metadata_path = folder / METADATA_FILE

    for path in (model_path, metadata_path):
        if not path.exists():
            raise FileNotFoundError(path)

    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    booster = lgb.Booster(model_file=str(model_path))
    forecaster = LightGBMForecaster.from_booster(
        booster, metadata["params"], metadata["features"], metadata["zone_categories"]
    )

    return forecaster, metadata
