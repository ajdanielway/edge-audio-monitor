"""Alert manager that evaluates events against configured rules."""

from __future__ import annotations

import asyncio
import logging
import time

from edge.alerts.rules import Alert, AlertRule, ThresholdRule
from edge.config import AppConfig
from edge.pipeline.event_bus import Event, EventBus

logger = logging.getLogger(__name__)


class AlertManager:
    """Evaluates sound events and dB levels against alert rules."""

    def __init__(self, config: AppConfig, event_bus: EventBus):
        self.event_bus = event_bus
        self._running = False
        self._tasks: list[asyncio.Task] = []

        # Build rules from config
        self.alert_rules: list[AlertRule] = [
            AlertRule(
                name=r.name,
                event_type=r.event_type,
                min_confidence=r.min_confidence,
                cooldown_seconds=r.cooldown_seconds,
                enabled=r.enabled,
            )
            for r in config.alerts.rules
        ]
        self.threshold_rules: list[ThresholdRule] = [
            ThresholdRule(
                name=t.name,
                db_threshold=t.db_threshold,
                duration_seconds=t.duration_seconds,
                cooldown_seconds=t.cooldown_seconds,
                enabled=t.enabled,
            )
            for t in config.alerts.thresholds
        ]

        # Cooldown tracking: rule_name -> last triggered timestamp
        self._last_triggered: dict[str, float] = {}
        # dB threshold tracking: rule_name -> first exceeded timestamp
        self._db_exceeded_since: dict[str, float] = {}

        # Alert history
        self.alert_history: list[Alert] = []

    async def start(self) -> None:
        """Start listening for events."""
        self._running = True
        self._classification_queue = self.event_bus.subscribe("sound_event")
        self._level_queue = self.event_bus.subscribe("audio_level")

        self._tasks = [
            asyncio.create_task(self._process_sound_events(), name="alert_sound_events"),
            asyncio.create_task(self._process_levels(), name="alert_levels"),
        ]
        logger.info("Alert manager started with %d event rules, %d threshold rules",
                     len(self.alert_rules), len(self.threshold_rules))

    async def stop(self) -> None:
        self._running = False
        for task in self._tasks:
            task.cancel()
        if self._tasks:
            await asyncio.gather(*self._tasks, return_exceptions=True)
        self._tasks.clear()

    def _check_cooldown(self, rule_name: str, cooldown_seconds: float) -> bool:
        """Return True if the rule is NOT in cooldown (can fire)."""
        last = self._last_triggered.get(rule_name, 0)
        return (time.time() - last) >= cooldown_seconds

    def _fire_alert(self, alert: Alert) -> None:
        """Record and publish an alert."""
        alert.timestamp = time.time()
        self.alert_history.append(alert)
        if len(self.alert_history) > 1000:
            self.alert_history = self.alert_history[-500:]
        self._last_triggered[alert.rule_name] = alert.timestamp
        self.event_bus.publish_sync(Event(
            event_type="alert",
            timestamp=alert.timestamp,
            data={
                "rule_name": alert.rule_name,
                "event_type": alert.event_type,
                "confidence": alert.confidence,
                "message": alert.message,
            },
        ))
        logger.info("ALERT: %s — %s (confidence: %.2f)", alert.rule_name, alert.message, alert.confidence)

    async def _process_sound_events(self) -> None:
        """Match sound events against alert rules."""
        while self._running:
            try:
                event: Event = await self._classification_queue.get()
                event_type = event.data.get("event", "")
                confidence = event.data.get("confidence", 0.0)

                for rule in self.alert_rules:
                    if not rule.enabled:
                        continue
                    if rule.event_type != event_type:
                        continue
                    if confidence < rule.min_confidence:
                        continue
                    if not self._check_cooldown(rule.name, rule.cooldown_seconds):
                        continue

                    self._fire_alert(Alert(
                        rule_name=rule.name,
                        event_type=event_type,
                        confidence=confidence,
                        message=f"{rule.name} detected ({confidence:.0%} confidence)",
                    ))
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error("Error processing sound event: %s", e)

    async def _process_levels(self) -> None:
        """Match dB levels against threshold rules."""
        while self._running:
            try:
                event: Event = await self._level_queue.get()
                db = event.data.get("db", -100.0)
                now = time.time()

                for rule in self.threshold_rules:
                    if not rule.enabled:
                        continue

                    if db >= rule.db_threshold:
                        if rule.name not in self._db_exceeded_since:
                            self._db_exceeded_since[rule.name] = now

                        elapsed = now - self._db_exceeded_since[rule.name]
                        if elapsed >= rule.duration_seconds:
                            if self._check_cooldown(rule.name, rule.cooldown_seconds):
                                self._fire_alert(Alert(
                                    rule_name=rule.name,
                                    event_type="loud_noise",
                                    confidence=1.0,
                                    message=f"{rule.name}: {db:.1f} dB for {elapsed:.1f}s",
                                ))
                                self._db_exceeded_since.pop(rule.name, None)
                    else:
                        self._db_exceeded_since.pop(rule.name, None)
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error("Error processing audio level: %s", e)
