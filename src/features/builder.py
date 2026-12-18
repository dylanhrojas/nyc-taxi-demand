import pandas as pd


def build_features(data: pd.DataFrame) -> pd.DataFrame:
    """Add forecasting features that only use data before the forecast origin.

    Assumes consecutive hourly rows per zone, sorted by `hour_ts`.

    Args:
        data (pd.DataFrame): hourly rows with `zone_id`, `hour_ts` and `pickups`.

    Returns:
        pd.DataFrame: copy of `data` with the same rows and order, plus the
        feature columns. The first 24 (or 168) rows of each zone have NaN lags.
    """
    features = data.copy()

    features["lag_24h"] = features.groupby("zone_id")["pickups"].shift(24)
    features["lag_168h"] = features.groupby("zone_id")["pickups"].shift(168)

    return features
