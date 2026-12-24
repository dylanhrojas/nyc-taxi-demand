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
