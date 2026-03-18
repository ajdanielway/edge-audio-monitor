"""YAMNet TFLite classifier for sound event detection."""

from __future__ import annotations

import csv
import logging
from dataclasses import dataclass
from pathlib import Path

import numpy as np

logger = logging.getLogger(__name__)

# YAMNet expects 0.975 seconds of audio at 16 kHz
YAMNET_INPUT_SAMPLES = 15600
YAMNET_SAMPLE_RATE = 16000


@dataclass
class ClassificationResult:
    class_index: int
    class_name: str
    confidence: float


class YAMNetClassifier:
    """Wraps TFLite interpreter for YAMNet audio classification."""

    def __init__(self, model_path: str | Path, class_map_path: str | Path):
        self.model_path = Path(model_path)
        self.class_map_path = Path(class_map_path)
        self.class_names: list[str] = []
        self._interpreter = None

        self._load_class_map()
        self._load_model()

    def _load_class_map(self) -> None:
        """Load the YAMNet class index -> display name mapping."""
        self.class_names = []
        with open(self.class_map_path, newline="") as f:
            reader = csv.DictReader(f)
            for row in reader:
                self.class_names.append(row["display_name"])
        logger.info("Loaded %d YAMNet class names", len(self.class_names))

    def _load_model(self) -> None:
        """Load the TFLite model."""
        try:
            import tflite_runtime.interpreter as tflite
            self._interpreter = tflite.Interpreter(model_path=str(self.model_path))
        except ImportError:
            import tensorflow as tf
            self._interpreter = tf.lite.Interpreter(model_path=str(self.model_path))

        self._interpreter.allocate_tensors()
        self._input_details = self._interpreter.get_input_details()
        self._output_details = self._interpreter.get_output_details()
        logger.info("YAMNet TFLite model loaded from %s", self.model_path)

    def classify(self, audio_samples: np.ndarray, top_k: int = 10) -> list[ClassificationResult]:
        """Classify an audio window.

        Args:
            audio_samples: Float32 array of 15600 samples (0.975s at 16 kHz).
            top_k: Number of top results to return.

        Returns:
            List of ClassificationResult sorted by confidence descending.
        """
        if len(audio_samples) != YAMNET_INPUT_SAMPLES:
            # Pad or truncate to expected length
            padded = np.zeros(YAMNET_INPUT_SAMPLES, dtype=np.float32)
            n = min(len(audio_samples), YAMNET_INPUT_SAMPLES)
            padded[:n] = audio_samples[:n]
            audio_samples = padded

        input_data = audio_samples.astype(np.float32)
        # Match the model's expected input shape (typically [15600])
        expected_shape = self._input_details[0]["shape"]
        input_data = input_data.reshape(expected_shape)
        self._interpreter.set_tensor(self._input_details[0]["index"], input_data)
        self._interpreter.invoke()
        scores = self._interpreter.get_tensor(self._output_details[0]["index"])
        if scores.ndim > 1:
            scores = scores[0]

        top_indices = np.argsort(scores)[::-1][:top_k]
        results = []
        for idx in top_indices:
            name = self.class_names[idx] if idx < len(self.class_names) else f"class_{idx}"
            results.append(ClassificationResult(
                class_index=int(idx),
                class_name=name,
                confidence=float(scores[idx]),
            ))
        return results

    def get_raw_scores(self, audio_samples: np.ndarray) -> np.ndarray:
        """Get the full 521-class score vector."""
        if len(audio_samples) != YAMNET_INPUT_SAMPLES:
            padded = np.zeros(YAMNET_INPUT_SAMPLES, dtype=np.float32)
            n = min(len(audio_samples), YAMNET_INPUT_SAMPLES)
            padded[:n] = audio_samples[:n]
            audio_samples = padded

        input_data = audio_samples.astype(np.float32)
        expected_shape = self._input_details[0]["shape"]
        input_data = input_data.reshape(expected_shape)
        self._interpreter.set_tensor(self._input_details[0]["index"], input_data)
        self._interpreter.invoke()
        scores = self._interpreter.get_tensor(self._output_details[0]["index"])
        if scores.ndim > 1:
            scores = scores[0]
        return scores.copy()
