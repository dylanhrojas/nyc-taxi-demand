import pathlib

import pandas as pd

from src.models.analysis import error_by_group

INPUT_PATH = (
    pathlib.Path(__file__).resolve().parents[1] / "data" / "analysis" / "predictions.parquet"
)
ZONES_PATH = pathlib.Path(__file__).resolve().parents[1] / "docs" / "taxi_zone_lookup.csv"


def by_zone(predictions: pd.DataFrame, zones: pd.DataFrame) -> pd.DataFrame:
    """Build the per-zone error table for the three models.

    Args:
        predictions (pd.DataFrame): output of `collect_predictions`, with `model`,
            `zone_id`, `pickups` and `abs_err`.
        zones (pd.DataFrame): zone names, with `zone_id` and `zone_name`.

    Returns:
        pd.DataFrame: one row per zone, sorted by `mae_lightgbm` descending, with
        `mae_<model>` and `wape_<model>` for each model, `volume` (mean `pickups`
        per hour), `zone_name` and `improvement_vs_naive`
        (`1 - mae_lightgbm / mae_seasonal_naive`).
    """
    metrics_by_zone = error_by_group(predictions, by=["zone_id"])
    mae_by_zone = metrics_by_zone.pivot(index="zone_id", columns="model", values="mae").add_prefix(
        "mae_"
    )
    wape_by_zone = metrics_by_zone.pivot(
        index="zone_id", columns="model", values="wape"
    ).add_prefix("wape_")
    volume_by_zone = metrics_by_zone.groupby("zone_id")["volume"].first()

    metrics_table = pd.concat([mae_by_zone, wape_by_zone, volume_by_zone], axis=1).reset_index()

    merged = pd.merge(metrics_table, zones, how="left", on="zone_id")
    merged["improvement_vs_naive"] = 1 - merged["mae_lightgbm"] / merged["mae_seasonal_naive"]
    merged = merged.sort_values(by="mae_lightgbm", ascending=False)

    assert merged["zone_name"].notna().all()
    return merged


def main() -> None:
    predictions = pd.read_parquet(INPUT_PATH)
    zones = pd.read_csv(ZONES_PATH)[["LocationID", "Zone"]].rename(
        columns={"LocationID": "zone_id", "Zone": "zone_name"}
    )
    result = by_zone(predictions, zones)

    mae_cols = ["zone_name", "volume", "mae_seasonal_naive", "mae_last_24h", "mae_lightgbm"]
    mae_table = result[[*mae_cols, "improvement_vs_naive"]].round(2)
    print(mae_table.to_string(index=False))

    wape_cols = ["zone_name", "wape_seasonal_naive", "wape_last_24h", "wape_lightgbm"]
    wape_table = result.sort_values("wape_lightgbm", ascending=False)[wape_cols].round(3)
    print(wape_table.to_string(index=False))


if __name__ == "__main__":
    main()
