import pathlib

import numpy as np
import pandas as pd
from pandas.tseries.holiday import USFederalHolidayCalendar

from src.models.analysis import error_by_group

INPUT_PATH = (
    pathlib.Path(__file__).resolve().parents[1] / "data" / "analysis" / "predictions.parquet"
)
ZONES_PATH = pathlib.Path(__file__).resolve().parents[1] / "docs" / "taxi_zone_lookup.csv"


def pivot_models(metrics: pd.DataFrame, index: str) -> pd.DataFrame:
    """Reshape `error_by_group` output to one row per group, with a column per model.

    Args:
        metrics (pd.DataFrame): output of `error_by_group` with `by=[index]`.
        index (str): the grouping column, for example `"zone_id"` or `"hour"`.

    Returns:
        pd.DataFrame: one row per group, with `index`, `mae_<model>`, `wape_<model>`,
        `volume` (mean `pickups` per row) and `improvement_vs_naive`
        (`1 - mae_lightgbm / mae_seasonal_naive`).
    """
    mae = metrics.pivot(index=index, columns="model", values="mae").add_prefix("mae_")
    wape = metrics.pivot(index=index, columns="model", values="wape").add_prefix("wape_")
    volume = metrics.groupby(index)["volume"].first()

    table = pd.concat([mae, wape, volume], axis=1).reset_index()
    table["improvement_vs_naive"] = 1 - table["mae_lightgbm"] / table["mae_seasonal_naive"]

    return table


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
    metrics_table = pivot_models(metrics_by_zone, index="zone_id")

    merged = pd.merge(metrics_table, zones, how="left", on="zone_id")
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


def add_time_columns(predictions: pd.DataFrame) -> pd.DataFrame:
    """Add the hour of day and the day type (weekday or weekend) to the predictions.

    Args:
        predictions (pd.DataFrame): predictions with an `hour_ts` column.

    Returns:
        pd.DataFrame: copy of `predictions` with `hour` (0 to 23) and `day_type`
        (`"weekend"` for Saturday and Sunday, `"weekday"` otherwise).
    """
    with_time = predictions.copy()
    with_time["hour"] = with_time["hour_ts"].dt.hour
    with_time["day_type"] = np.where(with_time["hour_ts"].dt.day_of_week >= 5, "weekend", "weekday")
    return with_time


def by_hour(predictions: pd.DataFrame) -> pd.DataFrame:
    """Build the error table by hour of day for the three models.

    Args:
        predictions (pd.DataFrame): output of `collect_predictions`, with `model`,
            `hour_ts`, `pickups` and `abs_err`.

    Returns:
        pd.DataFrame: one row per hour (0 to 23), in hour order, with `mae_<model>`,
        `wape_<model>`, `volume` (mean `pickups` per zone and hour) and
        `improvement_vs_naive` (`1 - mae_lightgbm / mae_seasonal_naive`).
    """
    with_time = add_time_columns(predictions)
    return pivot_models(error_by_group(with_time, by=["hour"]), index="hour")


def by_daytype(predictions: pd.DataFrame) -> pd.DataFrame:
    """Build the error table for weekdays and weekends for the three models.

    Args:
        predictions (pd.DataFrame): output of `collect_predictions`, with `model`,
            `hour_ts`, `pickups` and `abs_err`.

    Returns:
        pd.DataFrame: one row for `weekday` and one for `weekend`, with `mae_<model>`,
        `wape_<model>`, `volume` (mean `pickups` per zone and hour) and
        `improvement_vs_naive` (`1 - mae_lightgbm / mae_seasonal_naive`).
    """
    with_time = add_time_columns(predictions)
    return pivot_models(error_by_group(with_time, by=["day_type"]), index="day_type")


def worst_days(predictions: pd.DataFrame) -> pd.DataFrame:
    """Rank the days of the test period by LightGBM error.

    Args:
        predictions (pd.DataFrame): output of `collect_predictions`, with `model`,
            `hour_ts`, `pickups` and `abs_err`.

    Returns:
        pd.DataFrame: one row per day from September to December 2025, sorted by `mae`
        descending, with `date`, `mae`, `wape`, `volume` (mean `pickups` per zone and
        hour), `is_holiday` and `is_holiday_adjacent` (US federal holidays).
    """
    filtered = predictions[predictions["model"] == "lightgbm"].copy()
    filtered["date"] = filtered["hour_ts"].dt.normalize()
    mae_by_date = error_by_group(filtered, by=["date"])

    holidays = USFederalHolidayCalendar().holidays(
        start=mae_by_date["date"].min() - pd.Timedelta(days=1),
        end=mae_by_date["date"].max() + pd.Timedelta(days=1),
    )
    mae_by_date["is_holiday"] = mae_by_date["date"].isin(holidays)
    mae_by_date["is_holiday_adjacent"] = (mae_by_date["date"] - pd.Timedelta(days=1)).isin(
        holidays
    ) | (mae_by_date["date"] + pd.Timedelta(days=1)).isin(holidays)

    return mae_by_date.sort_values("mae", ascending=False)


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
    print(
        gap_by_date.head(10)
        .round({"mae_lightgbm": 2, "mae_seasonal_naive": 2, "gap": 2})
        .to_string(index=False)
    )

    def improvement(days: pd.DataFrame) -> float:
        return 1 - days["mae_lightgbm"].mean() / days["mae_seasonal_naive"].mean()

    holiday_days = gap_by_date["is_holiday"] | gap_by_date["is_holiday_adjacent"]
    print(f"\nImprovement, all December: {improvement(gap_by_date):.1%}")
    no_holiday = improvement(gap_by_date[~holiday_days])
    print(f"Improvement, without holiday and adjacent days: {no_holiday:.1%}")

    columns = [
        "volume",
        "mae_seasonal_naive",
        "mae_lightgbm",
        "wape_seasonal_naive",
        "wape_lightgbm",
        "improvement_vs_naive",
    ]

    print("\n== By hour ==")
    hour_table = by_hour(predictions)
    print(hour_table[["hour", *columns]].round(3).to_string(index=False))

    print("\n== Weekday vs weekend ==")
    day_type_table = by_daytype(predictions)
    print(day_type_table[["day_type", *columns]].round(3).to_string(index=False))

    print("\n== Worst days by MAE (LightGBM) ==")
    days = worst_days(predictions)
    day_columns = ["date", "mae", "wape", "volume", "is_holiday", "is_holiday_adjacent"]
    rounding = {"mae": 2, "wape": 3, "volume": 1}
    print(days[day_columns].head(10).round(rounding).to_string(index=False))

    print("\n== Worst days by WAPE (LightGBM) ==")
    worst_by_wape = days.sort_values("wape", ascending=False)
    print(worst_by_wape[day_columns].head(10).round(rounding).to_string(index=False))


if __name__ == "__main__":
    main()
