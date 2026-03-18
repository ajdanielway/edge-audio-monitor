"""Map YAMNet's 521 AudioSet classes to target sound events."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

# YAMNet class indices for our target sound events.
# Derived from yamnet_class_map.csv.
TARGET_EVENTS: dict[str, list[int]] = {
    "door_knock": [353, 348, 352],       # Knock, Door, Slam
    "glass_break": [435, 437, 464],      # Glass, Shatter, Breaking
    "baby_cry": [20],                     # Baby cry, infant cry
    "smoke_alarm": [393],                 # Smoke detector, smoke alarm
    "dog_bark": [70, 69, 75],            # Bark, Dog, Whimper
}


@dataclass
class MappedEvent:
    event_type: str
    confidence: float
    source_indices: list[int]


class EventMapper:
    """Maps raw YAMNet scores to target event categories."""

    def __init__(self, confidence_threshold: float = 0.3):
        self.confidence_threshold = confidence_threshold

    def map_scores(self, scores: np.ndarray) -> list[MappedEvent]:
        """Map 521-class score vector to target events above threshold.

        Args:
            scores: Array of 521 confidence scores from YAMNet.

        Returns:
            List of MappedEvent sorted by confidence, descending.
        """
        results = []
        for event_type, indices in TARGET_EVENTS.items():
            valid_indices = [i for i in indices if i < len(scores)]
            if not valid_indices:
                continue
            event_score = float(max(scores[i] for i in valid_indices))
            if event_score >= self.confidence_threshold:
                results.append(MappedEvent(
                    event_type=event_type,
                    confidence=event_score,
                    source_indices=valid_indices,
                ))
        return sorted(results, key=lambda e: e.confidence, reverse=True)

    def get_top_event(self, scores: np.ndarray) -> MappedEvent | None:
        """Get the highest-confidence target event, or None."""
        events = self.map_scores(scores)
        return events[0] if events else None
