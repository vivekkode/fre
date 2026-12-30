"""Health and readiness endpoints."""
from __future__ import annotations

from fastapi import APIRouter

from freshcast import __version__
from freshcast.ml import registry

router = APIRouter(tags=["health"])


@router.get("/health")
def health() -> dict:
    return {"status": "ok", "version": __version__}


@router.get("/ready")
def ready() -> dict:
    return {"status": "ok", "model_trained": registry.model_exists()}
