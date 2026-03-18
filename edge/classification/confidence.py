"""Confidence evaluation and cloud escalation logic."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from edge.classification.event_mapper import MappedEvent


class ConfidenceLevel(Enum):
    HIGH = "high"        # Handle locally — confident classification
    AMBIGUOUS = "ambiguous"  # Send to cloud for second opinion
    LOW = "low"          # Ignore — below minimum threshold


@dataclass
class ConfidenceDecision:
    level: ConfidenceLevel
    event: MappedEvent | None
    should_escalate: bool


class ConfidenceEvaluator:
    """Evaluates classification confidence and decides whether to escalate to cloud."""

    def __init__(self, ambiguity_low: float = 0.3, ambiguity_high: float = 0.7):
        self.ambiguity_low = ambiguity_low
        self.ambiguity_high = ambiguity_high

    def evaluate(self, event: MappedEvent | None) -> ConfidenceDecision:
        """Evaluate a mapped event's confidence level.

        Args:
            event: The top mapped event from EventMapper, or None.

        Returns:
            ConfidenceDecision with level and escalation flag.
        """
        if event is None or event.confidence < self.ambiguity_low:
            return ConfidenceDecision(
                level=ConfidenceLevel.LOW,
                event=event,
                should_escalate=False,
            )

        if event.confidence >= self.ambiguity_high:
            return ConfidenceDecision(
                level=ConfidenceLevel.HIGH,
                event=event,
                should_escalate=False,
            )

        # Ambiguous — between low and high thresholds
        return ConfidenceDecision(
            level=ConfidenceLevel.AMBIGUOUS,
            event=event,
            should_escalate=True,
        )
