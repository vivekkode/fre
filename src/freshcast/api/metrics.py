"""Model-quality metrics endpoint (reads the evaluation report produced at train time)."""
from __future__ import annotations

from fastapi import APIRouter

from freshcast.ml import registry
from freshcast.schemas import MetricsResponse

router = APIRouter(tags=["metrics"])


@router.get("/metrics/model", response_model=MetricsResponse)
def model_metrics() -> MetricsResponse:
    meta = registry.load_metadata()
    return MetricsResponse(
        model_version=str(meta.get("version", "unknown")),
        trained_at=meta.get("trained_at"),
        forecast_metrics=meta.get("forecast_metrics", {}),
        waste_simulation=meta.get("waste_simulation", {}),
    )
