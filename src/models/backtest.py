import numpy as np
import pandas as pd

from src.models.metrics import mae, wape

TEST_MONTHS = ("2025-09", "2025-10", "2025-11", "2025-12")


def split_fold(data: pd.DataFrame, test_month: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Split data into the train and test rows of one fold.

    Args:
        data (pd.DataFrame): complete DataFrame, with `hour_ts`.
        test_month (str): test month as "YYYY-MM", for example "2025-09".

    Raises:
        ValueError: if `hour_ts` not in columns.
        ValueError: if train or test are empty.

    Returns:
        tuple[pd.DataFrame, pd.DataFrame]: train and test rows for the fold.
    """
    if "hour_ts" not in data.columns:
        raise ValueError("data must contain an 'hour_ts' column")

    month_start = pd.Timestamp(test_month)
    month_end = month_start + pd.DateOffset(months=1)

    train = data[data["hour_ts"] < month_start].copy()
    test = data[(data["hour_ts"] >= month_start) & (data["hour_ts"] < month_end)].copy()

    if len(train) == 0 or len(test) == 0:
        raise ValueError("train and test must not be empty")

    return train, test


def run_backtest(
    data: pd.DataFrame, model, model_name: str, test_months: tuple[str, ...] = TEST_MONTHS
) -> pd.DataFrame:
    """Traverse TEST_MONTHS and run backtest for model using fit and predict.

    Args:
        data (pd.DataFrame): rows for backtest, splitting for training and testing.
        model: baseline or trained model with `fit(train)` and `predict(rows)` methods.
        model_name (str): label written in the `model` column of the results.
        test_months (tuple[str, ...]): test months as "YYYY-MM". Default TEST_MONTHS.

    Returns:
        pd.DataFrame: A row by fold with `model`, `test_month`, `mae` and `wape`
        and overall results.
    """
    backtest_result = {"model": [], "test_month": [], "mae": [], "wape": []}

    true_by_fold, pred_by_fold = [], []
    for test_month in test_months:
        train, test = split_fold(data, test_month=test_month)
        model.fit(train)
        predictions = model.predict(test.drop(columns="pickups"))
        mae_fold = mae(test["pickups"], predictions)
        wape_fold = wape(test["pickups"], predictions)

        backtest_result["model"].append(model_name)
        backtest_result["test_month"].append(test_month)
        backtest_result["mae"].append(mae_fold)
        backtest_result["wape"].append(wape_fold)

        true_by_fold.append(test["pickups"].to_numpy())
        pred_by_fold.append(predictions)

    all_true = np.concatenate(true_by_fold)
    all_pred = np.concatenate(pred_by_fold)

    backtest_result["model"].append(model_name)
    backtest_result["test_month"].append("overall")
    backtest_result["mae"].append(mae(all_true, all_pred))
    backtest_result["wape"].append(wape(all_true, all_pred))

    return pd.DataFrame(backtest_result)
