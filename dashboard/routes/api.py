"""REST API endpoints for dashboard configuration and data."""

from __future__ import annotations

import time
from typing import Any

from fastapi import APIRouter

router = APIRouter()

# These will be set during app startup
_config: Any = None
_alert_manager: Any = None
_pipeline: Any = None
_start_time: float = time.time()


def set_app_state(config, alert_manager, pipeline) -> None:
    """Set application state references for API handlers."""
    global _config, _alert_manager, _pipeline, _start_time
    _config = config
    _alert_manager = alert_manager
    _pipeline = pipeline
    _start_time = time.time()


@router.get("/status")
async def get_status():
    """Get device and pipeline status."""
    return {
        "status": "running",
        "uptime_seconds": round(time.time() - _start_time, 1),
        "audio_active": _pipeline.capture.is_active if _pipeline else False,
        "classifier_loaded": _pipeline.classifier is not None if _pipeline else False,
    }


@router.get("/events")
async def get_events(limit: int = 100):
    """Get recent alert history."""
    if _alert_manager is None:
        return {"events": []}

    alerts = _alert_manager.alert_history[-limit:]
    return {
        "events": [
            {
                "rule_name": a.rule_name,
                "event_type": a.event_type,
                "confidence": a.confidence,
                "message": a.message,
                "timestamp": a.timestamp,
            }
            for a in reversed(alerts)
        ]
    }


@router.get("/config")
async def get_config():
    """Get current alert configuration."""
    if _config is None:
        return {"rules": [], "thresholds": []}

    return {
        "rules": [
            {
                "name": r.name,
                "event_type": r.event_type,
                "min_confidence": r.min_confidence,
                "cooldown_seconds": r.cooldown_seconds,
                "enabled": r.enabled,
            }
            for r in _config.alerts.rules
        ],
        "thresholds": [
            {
                "name": t.name,
                "db_threshold": t.db_threshold,
                "duration_seconds": t.duration_seconds,
                "cooldown_seconds": t.cooldown_seconds,
                "enabled": t.enabled,
            }
            for t in _config.alerts.thresholds
        ],
    }
