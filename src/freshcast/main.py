"""FastAPI application factory and ASGI entrypoint."""
from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from freshcast import __version__
from freshcast.api import forecast, health, items, metrics, recommendations
from freshcast.config import get_settings
from freshcast.db import init_db
from freshcast.logging_config import configure_logging


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    configure_logging(settings.log_level)
    init_db()  # dev/demo convenience; production uses Alembic migrations.
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version=__version__,
        description=(
            "Perishable demand forecasting + waste-cost-aware order optimization "
            "and dynamic markdown recommendations."
        ),
        lifespan=lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    for module in (health, items, forecast, recommendations, metrics):
        app.include_router(module.router, prefix="/api/v1")

    @app.get("/")
    def root() -> dict:
        return {"service": settings.app_name, "version": __version__, "docs": "/docs"}

    return app


app = create_app()
