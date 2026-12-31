import pathlib
from contextlib import asynccontextmanager

import pandas as pd
from fastapi import FastAPI, HTTPException, Request

from src.api.forecasting import InsufficientHistoryError, UnknownZoneError, forecast_day
from src.api.schemas import ForecastRequest, ForecastResponse
from src.models.model_artifact import load_artifact

DATA_DIR = pathlib.Path(__file__).resolve().parents[2] / "data" / "curated_hourly"
LATEST_FOLDER = (
    pathlib.Path(__file__).resolve().parents[2] / "data" / "models" / "lightgbm" / "latest"
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Load the history and the latest model artifact at startup."""
    app.state.history = (
        pd.read_parquet(DATA_DIR).sort_values(by=["zone_id", "hour_ts"]).reset_index(drop=True)
    )
    app.state.model, app.state.metadata = load_artifact(LATEST_FOLDER)

    yield


app = FastAPI(title="Forecast API", lifespan=lifespan)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/forecast", response_model=ForecastResponse)
def forecast(body: ForecastRequest, request: Request):
    state = request.app.state

    try:
        result = forecast_day(state.history, state.model, body.zone_id, body.date)
    except UnknownZoneError as e:
        raise HTTPException(status_code=404, detail=str(e)) from e
    except InsufficientHistoryError as e:
        raise HTTPException(status_code=422, detail=str(e)) from e

    return ForecastResponse(
        zone_id=body.zone_id,
        date=body.date,
        model_version=state.metadata["run_id"],
        forecast=result.to_dict("records"),
    )
