import pandas as pd

from src.models.backtest import split_fold

TEST_MONTHS = ("2025-09", "2025-10", "2025-11", "2025-12")


def collect_predictions(
    data: pd.DataFrame, models: dict, test_months: tuple[str, ...] = TEST_MONTHS
) -> pd.DataFrame:
    """Collect the per-row predictions of several models on every backtest fold.

    Args:
        data (pd.DataFrame): rows for predictions, splitting for training and testing.
            Must have `hour_ts`, `zone_id`, `pickups` and the columns used by models.
        models (dict): models by name, {name: model}. Each one has fit(train) and predict(rows);
            the name goes to the `model` column.
        test_months (tuple[str, ...]): test months as "YYYY-MM", for example "2025-09".
            Default TEST_MONTHS.

    Returns:
        pd.DataFrame: one row per model, zone and test hour, with `hour_ts`,
    `zone_id`, `pickups`, `test_month`, `model`, `pred` and `abs_err`
    (absolute error, `|pickups - pred|`).
    """
    frames = []
    for test_month in test_months:
        train, test = split_fold(data, test_month=test_month)
        for name, model in models.items():
            model.fit(train)
            predictions = model.predict(test.drop(columns="pickups"))
            frame = test[["hour_ts", "zone_id", "pickups"]].copy()
            frame["test_month"] = test_month
            frame["model"] = name
            frame["pred"] = predictions
            frames.append(frame)

    out = pd.concat(frames, ignore_index=True)
    out["abs_err"] = (out["pickups"] - out["pred"]).abs()
    return out


def error_by_group(predictions: pd.DataFrame, by: list[str]) -> pd.DataFrame:
    """Compute MAE, WAPE and mean demand for each model and group.

    Args:
        predictions (pd.DataFrame): output of `collect_predictions`, with `model`,
            `pickups` and `abs_err`.
        by (list[str]): extra columns to group by besides `model`, for example
            `["zone_id"]`. An empty list gives one row per model.

    Raises:
        ValueError: if `model`, `pickups`, `abs_err` or any column in `by` is missing.

    Returns:
        pd.DataFrame: one row per group, with `model`, the columns in `by`, `mae`,
        `wape` (fraction, not multiplied by 100) and `volume` (mean `pickups` per
        row). `wape` is NaN when the group's total `pickups` is 0.
    """
    required = {"model", "pickups", "abs_err", *by}
    missing = required - set(predictions.columns)
    if missing:
        raise ValueError(f"missing columns: {sorted(missing)}")

    grouped = predictions.groupby(["model", *by], observed=True)
    sum_by_group = grouped.agg(
        abs_err_sum=("abs_err", "sum"), pickups_sum=("pickups", "sum"), n_rows=("pickups", "size")
    )

    mae = sum_by_group["abs_err_sum"] / sum_by_group["n_rows"]
    wape = (sum_by_group["abs_err_sum"] / sum_by_group["pickups_sum"]).where(
        sum_by_group["pickups_sum"] != 0
    )
    volume = sum_by_group["pickups_sum"] / sum_by_group["n_rows"]

    result = pd.DataFrame({"mae": mae, "wape": wape, "volume": volume})
    return result.reset_index()
