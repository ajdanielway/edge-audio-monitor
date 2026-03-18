"""Wake word detection using openWakeWord."""

from __future__ import annotations

import logging
from typing import Optional

import numpy as np

logger = logging.getLogger(__name__)

# openWakeWord expects 80ms frames at 16 kHz = 1280 samples
WAKE_WORD_FRAME_SAMPLES = 1280


class WakeWordDetector:
    """Wraps openWakeWord for always-on wake word detection."""

    def __init__(self, model_paths: list[str] | None = None, threshold: float = 0.5):
        self.threshold = threshold
        self._model = None

        if model_paths:
            try:
                from openwakeword import Model as OWWModel
                self._model = OWWModel(wakeword_models=model_paths)
                logger.info("openWakeWord loaded with models: %s", model_paths)
            except ImportError:
                logger.warning("openwakeword not installed — wake word detection disabled")
            except Exception as e:
                logger.error("Failed to load wake word models: %s", e)

    @property
    def is_available(self) -> bool:
        return self._model is not None

    def process_frame(self, audio_frame: np.ndarray) -> Optional[str]:
        """Process a single audio frame (1280 samples at 16 kHz).

        Args:
            audio_frame: 1280 float32 samples.

        Returns:
            Wake word name if detected, else None.
        """
        if self._model is None:
            return None

        # openWakeWord expects int16 data
        int16_frame = (audio_frame * 32767).astype(np.int16)
        prediction = self._model.predict(int16_frame)

        for word, score in prediction.items():
            if score >= self.threshold:
                logger.info("Wake word detected: %s (score=%.2f)", word, score)
                return word

        return None
