"""Alert rule definitions."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class AlertRule:
    """Rule for triggering alerts on classified sound events."""
    name: str
    event_type: str
    min_confidence: float
    cooldown_seconds: float
    enabled: bool = True


@dataclass
class ThresholdRule:
    """Rule for triggering alerts when dB level exceeds a threshold."""
    name: str
    db_threshold: float
    duration_seconds: float
    cooldown_seconds: float
    enabled: bool = True


@dataclass
class Alert:
    """An alert that was triggered."""
    rule_name: str
    event_type: str
    confidence: float
    message: str
    timestamp: float = 0.0
