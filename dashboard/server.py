"""Dashboard FastAPI application."""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from dashboard.routes.api import router as api_router
from dashboard.routes.recordings import router as recordings_router
from dashboard.routes.ws import router as ws_router

STATIC_DIR = Path(__file__).parent / "static"


def create_dashboard_app() -> FastAPI:
    """Create and configure the dashboard FastAPI app."""
    app = FastAPI(title="Edge Audio Monitor Dashboard", version="0.1.0")

    # API and WebSocket routes
    app.include_router(ws_router)
    app.include_router(api_router, prefix="/api")
    app.include_router(recordings_router, prefix="/api")

    # Serve static files (HTML/CSS/JS)
    app.mount("/", StaticFiles(directory=str(STATIC_DIR), html=True), name="static")

    return app
