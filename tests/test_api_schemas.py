import datetime as dt

import pytest
from pydantic import ValidationError

from src.api.schemas import ForecastPoint, ForecastRequest, ForecastResponse

DATE = dt.date(2025, 12, 1)


def _make_points(date: dt.date = DATE) -> list[dict]:
    """Return the 24 valid hourly points of `date`, as dicts."""
    start = dt.datetime.combine(date, dt.time.min)

    return [{"hour_ts": start + dt.timedelta(hours=i), "pickups": 10.0 + i} for i in range(24)]


def _make_response(forecast: list[dict] | None = None) -> dict:
    """Return the dict of a valid response, with `forecast` replaced if given."""
    return {
        "zone_id": 138,
        "date": DATE,
        "model_version": "20261229T174706Z",
        "forecast": _make_points() if forecast is None else forecast,
    }


def _swapped() -> list[dict]:
    points = _make_points()
    points[0], points[1] = points[1], points[0]

    return points


def _skipped_hour() -> list[dict]:
    points = _make_points()
    points[5]["hour_ts"] += dt.timedelta(hours=1)

    return points


def _shifted_one_day() -> list[dict]:
    return _make_points(DATE + dt.timedelta(days=1))


def test_request_valid():
    request = ForecastRequest(zone_id=138, date="2025-12-01")

    assert request.zone_id == 138
    assert request.date == dt.date(2025, 12, 1)


@pytest.mark.parametrize(
    "payload",
    [
        {"date": "2025-12-01"},
        {"zone_id": 138},
        {"zone_id": 138, "date": "not-a-date"},
        {"zone_id": "abc", "date": "2025-12-01"},
    ],
    ids=["missing_zone_id", "missing_date", "bad_date", "bad_zone_id"],
)
def test_request_rejects_missing_or_bad_fields(payload):
    with pytest.raises(ValidationError):
        ForecastRequest(**payload)


def test_point_accepts_decimal_pickups():
    point = ForecastPoint(hour_ts=dt.datetime(2025, 12, 1, 0, 0), pickups=12.7)

    assert point.pickups == 12.7


@pytest.mark.parametrize(
    "pickups",
    [
        -1.0,
        float("inf"),
        float("nan"),
    ],
    ids=["negative", "inf", "nan"],
)
def test_point_rejects_negative_or_non_finite_pickups(pickups):
    with pytest.raises(ValidationError):
        ForecastPoint(hour_ts=dt.datetime(2025, 12, 1, 0, 0), pickups=pickups)


def test_response_valid():
    response = ForecastResponse(**_make_response())

    assert len(response.forecast) == 24
    assert response.model_version == "20261229T174706Z"
    assert response.forecast[0].hour_ts == dt.datetime.combine(DATE, dt.time.min)
    assert response.forecast[-1].hour_ts == dt.datetime.combine(DATE, dt.time(23, 0))


@pytest.mark.parametrize(
    "forecast",
    [
        _make_points()[:-1],
        _make_points() + _make_points()[:1],
    ],
    ids=["too_few", "too_many"],
)
def test_response_rejects_wrong_number_of_points(forecast):
    with pytest.raises(ValidationError, match="List should have"):
        ForecastResponse(**_make_response(forecast))


@pytest.mark.parametrize(
    "forecast",
    [_swapped(), _skipped_hour(), _shifted_one_day()],
    ids=["swapped", "skipped_hour", "shifted_one_day"],
)
def test_response_rejects_non_consecutive_hours(forecast):
    with pytest.raises(ValidationError, match="24 consecutive hours"):
        ForecastResponse(**_make_response(forecast))
