import os
import pathlib
import sys

import boto3

PREFIX = "curated/curated_hourly/"
DEST_DIR = pathlib.Path(__file__).resolve().parents[1] / "data" / "curated_hourly"


def get_bucket() -> str:
    bucket = os.environ.get("TAXI_BUCKET")
    if not bucket:
        sys.exit("Missing TAXI_BUCKET. Run with: uv run --env-file .env python ...")
    return bucket


def main() -> None:
    bucket = get_bucket()
    print(f"Exporting s3://{bucket}/{PREFIX}")
    s3 = boto3.client("s3")
    paginator = s3.get_paginator("list_objects_v2")
    objects = []

    for page in paginator.paginate(Bucket=bucket, Prefix=PREFIX):
        for obj in page.get("Contents", []):
            objects.append(obj)

    if len(objects) == 0:
        sys.exit(f"Error: No objects found in s3://{bucket}/{PREFIX}")

    local_paths = set()
    downloaded, skipped = 0, 0
    for obj in objects:
        relative_path = obj["Key"].removeprefix(PREFIX)
        local_path = DEST_DIR / relative_path
        local_paths.add(local_path)
        local_path.parent.mkdir(parents=True, exist_ok=True)

        if local_path.exists() and local_path.stat().st_size == obj["Size"]:
            skipped += 1
            continue

        s3.download_file(bucket, obj["Key"], local_path)
        downloaded += 1

    for path in DEST_DIR.rglob("*"):
        if path.is_file():
            if path not in local_paths:
                print(f"Warning: {path} is not in S3")

    print(f"Downloaded: {downloaded}, skipped: {skipped}, total: {len(objects)}")


if __name__ == "__main__":
    main()
