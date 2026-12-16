import pandas as pd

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
