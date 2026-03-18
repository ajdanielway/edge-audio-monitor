"""Cloud analysis FastAPI server."""

from __future__ import annotations

from fastapi import FastAPI

from cloud.routes.analysis import router as analysis_router
from cloud.routes.health import router as health_router


def create_cloud_app() -> FastAPI:
    """Create the cloud analysis FastAPI application."""
    app = FastAPI(title="Edge Audio Monitor - Cloud Analysis", version="0.1.0")
    app.include_router(health_router)
    app.include_router(analysis_router, prefix="/api/v1")
    return app
