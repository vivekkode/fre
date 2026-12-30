"""Forecasting endpoint."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from freshcast import services
from freshcast.api.deps import get_forecaster
from freshcast.db import get_db
from freshcast.ml import registry
from freshcast.ml.forecaster import QuantileForecaster
from freshcast.schemas import ForecastRequest, ForecastResponse

router = APIRouter(tags=["forecast"])


@router.post("/forecast", response_model=ForecastResponse)
def forecast(
    payload: ForecastRequest,
    db: Session = Depends(get_db),
    forecaster: QuantileForecaster = Depends(get_forecaster),
) -> ForecastResponse:
    try:
        rows = services.forecast_series(
            db, forecaster, payload.sku, payload.location_code, payload.horizon_days
        )
    except services.SeriesNotFoundError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(exc)) from exc

    meta = registry.load_metadata()
    return ForecastResponse(
        sku=payload.sku,
        location_code=payload.location_code,
        model_version=str(meta.get("version", "unknown")),
        forecasts=rows,
    )
