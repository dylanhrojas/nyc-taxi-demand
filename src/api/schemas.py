import datetime as dt
from typing import Annotated, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator


class ForecastRequest(BaseModel):
    """Request to forecast one day of hourly pickups for one zone.

    The forecast origin is always 00:00 of `date` and the horizon is always 24 hours.

    Attributes:
        zone_id (int): taxi zone to forecast.
        date (dt.date): day to forecast.
    """

    model_config = ConfigDict(extra="forbid")

    zone_id: int
    date: dt.date


class ForecastPoint(BaseModel):
    """Forecast of pickups for one hour.

    Attributes:
        hour_ts (dt.datetime): hour being forecast.
        pickups (float): predicted pickups, finite and not negative.
    """

    model_config = ConfigDict(extra="forbid")

    hour_ts: dt.datetime
    pickups: float = Field(ge=0, allow_inf_nan=False)


class ForecastResponse(BaseModel):
    """Forecast of the 24 hours of `date` for one zone.

    Attributes:
        zone_id (int): forecast zone.
        date (dt.date): forecast day.
        model_version (str): `run_id` of the model that made the forecast.
        forecast (list[ForecastPoint]): exactly 24 points, from 00:00 to 23:00 of `date`.
    """

    model_config = ConfigDict(extra="forbid")

    zone_id: int
    date: dt.date
    model_version: str
    forecast: Annotated[list[ForecastPoint], Field(min_length=24, max_length=24)]

    @model_validator(mode="after")
    def valid_forecast(self) -> Self:
        """Check that `forecast` has the 24 consecutive hours of `date`.

        Raises:
            ValueError: if any point is not the expected hour, counting from 00:00 of `date`.

        Returns:
            Self: the validated response.
        """
        start = dt.datetime.combine(self.date, dt.time.min)
        for i, forecast_point in enumerate(self.forecast):
            if forecast_point.hour_ts != start + dt.timedelta(hours=i):
                raise ValueError(
                    "forecast must be 24 consecutive hours from 00:00 to 23:00 of date"
                )
        return self
