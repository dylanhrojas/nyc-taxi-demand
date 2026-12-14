import pathlib
import sys

import pandas as pd

DATA_DIR = pathlib.Path(__file__).resolve().parents[1] / "data" / "curated_hourly"


def main() -> None:
    curated_hourly = pd.read_parquet(DATA_DIR)

    rows = len(curated_hourly)
    print(f"Rows: {rows}")
    if rows != 175200:
        sys.exit(f"Error: expected 175200 rows, got {rows}")

    unique_zones = curated_hourly["zone_id"].nunique()
    print(f"Zones: {unique_zones}")
    if unique_zones != 20:
        sys.exit(f"Error: expected 20 zones, got {unique_zones}")

    hours_per_zone = curated_hourly.groupby("zone_id")["hour_ts"].nunique()
    print(f"All zones have 8760 hours: {(hours_per_zone == 8760).all()}")
    if not (hours_per_zone == 8760).all():
        sys.exit(f"Error: zones without 8760 hours: {hours_per_zone[hours_per_zone != 8760]}")

    duplicates = curated_hourly.duplicated(subset=["zone_id", "hour_ts"]).sum()
    print(f"Duplicates (zone & hour): {duplicates}")
    if duplicates > 0:
        sys.exit(f"Error: found {duplicates} duplicated (zone_id, hour_ts) rows")


if __name__ == "__main__":
    main()
