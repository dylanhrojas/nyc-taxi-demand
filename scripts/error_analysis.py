import pathlib

import pandas as pd
from pandas.tseries.holiday import USFederalHolidayCalendar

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


def december_gap(predictions: pd.DataFrame) -> pd.DataFrame:
    """Compare seasonal naive and LightGBM day by day for December 2025.

    Args:
        predictions (pd.DataFrame): output of `collect_predictions`, with `model`,
            `test_month`, `hour_ts`, `pickups` and `abs_err`.

    Returns:
        pd.DataFrame: one row per day, sorted by `gap` descending, with `date`,
        `mae_seasonal_naive`, `mae_lightgbm`, `gap` (seasonal naive MAE minus
        LightGBM MAE), `is_holiday` and `is_holiday_adjacent` (US federal holidays).
    """
    filtered = predictions[
        (predictions["test_month"] == "2025-12")
        & (predictions["model"].isin(["seasonal_naive", "lightgbm"]))
    ].copy()
    filtered["date"] = filtered["hour_ts"].dt.normalize()
    metrics_by_date = error_by_group(filtered, by=["date"])
    mae_by_date = (
        metrics_by_date.pivot(index="date", columns="model", values="mae")
        .add_prefix("mae_")
        .reset_index()
    )

    mae_by_date["gap"] = mae_by_date["mae_seasonal_naive"] - mae_by_date["mae_lightgbm"]
    holidays = USFederalHolidayCalendar().holidays(
        start=mae_by_date["date"].min() - pd.Timedelta(days=1),
        end=mae_by_date["date"].max() + pd.Timedelta(days=1),
    )
    mae_by_date["is_holiday"] = mae_by_date["date"].isin(holidays)
    mae_by_date["is_holiday_adjacent"] = (mae_by_date["date"] - pd.Timedelta(days=1)).isin(
        holidays
    ) | (mae_by_date["date"] + pd.Timedelta(days=1)).isin(holidays)

    return mae_by_date.sort_values("gap", ascending=False)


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

    gap_by_date = december_gap(predictions)
    print("\n== December: days with the largest gap ==")
    print(gap_by_date.head(10).round(2).to_string(index=False))

    def improvement(days: pd.DataFrame) -> float:
        return 1 - days["mae_lightgbm"].mean() / days["mae_seasonal_naive"].mean()

    holiday_days = gap_by_date["is_holiday"] | gap_by_date["is_holiday_adjacent"]
    print(f"\nImprovement, all December: {improvement(gap_by_date):.1%}")
    no_holiday = improvement(gap_by_date[~holiday_days])
    print(f"Improvement, without holiday and adjacent days: {no_holiday:.1%}")


if __name__ == "__main__":
    main()
