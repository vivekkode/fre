"""Shared FastAPI dependencies."""
from __future__ import annotations

from functools import lru_cache

from fastapi import HTTPException, status

from freshcast.ml import registry
from freshcast.ml.forecaster import QuantileForecaster


@lru_cache
def _cached_model() -> QuantileForecaster:
    return registry.load_model()


def get_forecaster() -> QuantileForecaster:
    """Return the trained forecaster, or 503 if none has been trained yet."""
    try:
        return _cached_model()
    except FileNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc


def reset_model_cache() -> None:
    _cached_model.cache_clear()
