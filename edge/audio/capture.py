"""Audio capture using sounddevice."""

from __future__ import annotations

import logging

import numpy as np
import sounddevice as sd

from edge.audio.ring_buffer import RingBuffer
from edge.config import AudioConfig

logger = logging.getLogger(__name__)


class AudioCapture:
    """Captures audio from a microphone and writes to a ring buffer."""

    def __init__(self, config: AudioConfig, ring_buffer: RingBuffer):
        self.sample_rate = config.sample_rate
        self.channels = config.channels
        self.block_size = config.block_size
        self.device = config.device
        self.ring_buffer = ring_buffer
        self._stream: sd.InputStream | None = None

    def _audio_callback(self, indata: np.ndarray, frames: int, time_info, status) -> None:
        """Called by sounddevice on every audio block."""
        if status:
            logger.warning("Audio callback status: %s", status)
        # Take mono channel
        self.ring_buffer.write(indata[:, 0])

    def start(self) -> None:
        """Start the audio input stream."""
        logger.info(
            "Starting audio capture: %d Hz, %d ch, block_size=%d, device=%s",
            self.sample_rate, self.channels, self.block_size, self.device,
        )
        self._stream = sd.InputStream(
            samplerate=self.sample_rate,
            channels=self.channels,
            blocksize=self.block_size,
            dtype="float32",
            device=self.device,
            callback=self._audio_callback,
            latency="high",
        )
        self._stream.start()
        logger.info("Audio capture started")

    def stop(self) -> None:
        """Stop and close the audio stream."""
        if self._stream is not None:
            self._stream.stop()
            self._stream.close()
            self._stream = None
            logger.info("Audio capture stopped")

    @property
    def is_active(self) -> bool:
        return self._stream is not None and self._stream.active
