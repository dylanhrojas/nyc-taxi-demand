import numpy as np
import pandas as pd
import pytest

from src.features.builder import build_features

ZONES = (48, 132)
START = "2025-06-10"
N_HOURS = 30 * 24


def _build_frame(pickups_by_zone: dict[int, np.ndarray]) -> pd.DataFrame:
    """Deterministic data: zone 48 pickups = hour index (0..719), zone 132 = same + 1000."""
    hours = pd.date_range(START, periods=N_HOURS, freq="h")
    frames = [
        pd.DataFrame(
            {
                "zone_id": np.int32(zone),
                "hour_ts": hours,
                "pickups": pickups_by_zone[zone].astype("int64"),
            }
        )
        for zone in ZONES
    ]
    return pd.concat(frames, ignore_index=True)


@pytest.fixture
def data_known() -> pd.DataFrame:
    t = np.arange(N_HOURS)
    return _build_frame({48: t, 132: t + 1000})


@pytest.fixture
def data_random() -> pd.DataFrame:
    """Random pickups (0..300, zeros included) with a fixed seed."""
    rng = np.random.default_rng(42)
    return _build_frame({zone: rng.integers(0, 301, size=N_HOURS) for zone in ZONES})


def test_features_do_not_change_when_future_pickups_change(data_random):
    origin = pd.Timestamp("2025-06-25 00:00")
    changed = data_random.copy()
    changed.loc[changed["hour_ts"] >= origin, "pickups"] += 10000

    before = build_features(data_random)
    after = build_features(changed)

    safe = before["hour_ts"] < origin + pd.Timedelta(hours=24)
    feature_cols = [c for c in before.columns if c not in ("zone_id", "hour_ts", "pickups")]

    assert len(feature_cols) > 0
    pd.testing.assert_frame_equal(before.loc[safe, feature_cols], after.loc[safe, feature_cols])


def test_lags_and_rolling_features_match_known_values(data_known):
    result = build_features(data_known)

    row_48 = result[(result["zone_id"] == 48) & (result["hour_ts"] == "2025-06-25 10:00")].iloc[0]
    row_132 = result[(result["zone_id"] == 132) & (result["hour_ts"] == "2025-06-25 10:00")].iloc[0]

    assert row_48["lag_24h"] == 346
    assert row_48["lag_168h"] == 202
    assert row_132["lag_24h"] == 1346
    assert row_132["lag_168h"] == 1202

    assert row_48["mean_7d_same_hour"] == 274
    assert row_48["mean_prev_day"] == 347.5
    assert row_132["mean_7d_same_hour"] == 1274
    assert row_132["mean_prev_day"] == 1347.5

    first_48 = result[(result["zone_id"] == 48) & (result["hour_ts"] == "2025-06-10 00:00")].iloc[0]
    day2_48 = result[(result["zone_id"] == 48) & (result["hour_ts"] == "2025-06-11 00:00")].iloc[0]

    assert pd.isna(first_48["lag_24h"])
    assert pd.isna(first_48["lag_168h"])
    assert day2_48["lag_24h"] == 0
    assert pd.isna(day2_48["lag_168h"])

    assert pd.isna(first_48["mean_7d_same_hour"])
    assert pd.isna(first_48["mean_prev_day"])
    assert pd.isna(day2_48["mean_7d_same_hour"])
    assert day2_48["mean_prev_day"] == 11.5

    day8_48 = result[(result["zone_id"] == 48) & (result["hour_ts"] == "2025-06-17 00:00")].iloc[0]

    assert day8_48["mean_7d_same_hour"] == 72
    assert day8_48["mean_prev_day"] == 155.5


def test_output_has_no_forbidden_columns(data_random):
    result = build_features(data_random)
    feature_cols = [c for c in result.columns if c not in ("zone_id", "hour_ts", "pickups")]
    prohibited = {"zone_rank", "lag_1h", "roll_avg_24h", "pickups"}
    forbidden = prohibited - {"pickups"}

    assert set(feature_cols).isdisjoint(prohibited)
    assert forbidden.isdisjoint(result.columns)


def test_zones_are_independent(data_random):
    changed = data_random.copy()
    changed.loc[changed["zone_id"] == 48, "pickups"] += 10000

    before = build_features(data_random)
    after = build_features(changed)

    is_zone_132 = before["zone_id"] == 132

    feature_cols = [c for c in before.columns if c not in ("zone_id", "hour_ts", "pickups")]
    assert not before.loc[~is_zone_132, "lag_24h"].equals(after.loc[~is_zone_132, "lag_24h"])
    pd.testing.assert_frame_equal(
        before.loc[is_zone_132, feature_cols], after.loc[is_zone_132, feature_cols]
    )


def test_output_keeps_same_rows_and_order(data_random):
    result = build_features(data_random)

    assert len(result) == len(data_random)
    pd.testing.assert_series_equal(result["zone_id"], data_random["zone_id"])
    pd.testing.assert_series_equal(result["hour_ts"], data_random["hour_ts"])
    pd.testing.assert_index_equal(result.index, data_random.index)
    assert list(data_random.columns) == ["zone_id", "hour_ts", "pickups"]


def test_is_holiday_flags_known_holiday(data_random):
    result = build_features(data_random)
    date = result["hour_ts"].dt.normalize()

    cases = [
        # (date, is_holiday, is_holiday_adjacent)
        ("2025-06-12", 0, 0),
        ("2025-06-18", 0, 1),
        ("2025-06-19", 1, 0),
        ("2025-06-20", 0, 1),
        ("2025-07-03", 0, 1),
        ("2025-07-04", 1, 0),
        ("2025-07-05", 0, 1),
    ]
    for day, expected_holiday, expected_adjacent in cases:
        day_rows = result[date == pd.Timestamp(day)]
        assert len(day_rows) == 48
        assert (day_rows["is_holiday"] == expected_holiday).all()
        assert (day_rows["is_holiday_adjacent"] == expected_adjacent).all()
