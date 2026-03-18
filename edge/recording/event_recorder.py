"""Records audio clips around detected sound events."""

from __future__ import annotations

import asyncio
import logging
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
from scipy.io import wavfile

from edge.audio.ring_buffer import RingBuffer
from edge.config import AppConfig
from edge.pipeline.event_bus import Event, EventBus

logger = logging.getLogger(__name__)


class EventRecorder:
    """Subscribes to sound events and saves audio clips from the ring buffer."""

    def __init__(
        self,
        config: AppConfig,
        event_bus: EventBus,
        ring_buffer: RingBuffer,
    ):
        self.config = config
        self.event_bus = event_bus
        self.ring_buffer = ring_buffer
        self.sample_rate = config.audio.sample_rate
        self.duration_samples = int(config.recording.duration_seconds * self.sample_rate)
        self.storage_path = Path(config.recording.storage_path)
        self.max_files = config.recording.max_files
        self.enabled = config.recording.enabled
        self._task: asyncio.Task | None = None

    async def start(self) -> None:
        """Start listening for sound events to record."""
        if not self.enabled:
            logger.info("Event recording is disabled")
            return

        self.storage_path.mkdir(parents=True, exist_ok=True)
        self._task = asyncio.create_task(self._record_loop(), name="event_recorder")
        logger.info(
            "Event recorder started (%.1fs clips, storing in %s)",
            self.config.recording.duration_seconds,
            self.storage_path,
        )

    async def stop(self) -> None:
        """Stop the recorder."""
        if self._task is not None:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
            self._task = None
        logger.info("Event recorder stopped")

    async def _record_loop(self) -> None:
        """Main loop: wait for sound events and save audio clips."""
        queue = self.event_bus.subscribe("sound_event")
        try:
            while True:
                event: Event = await queue.get()
                try:
                    await self._save_clip(event)
                except Exception as e:
                    logger.error("Failed to save recording: %s", e)
        except asyncio.CancelledError:
            pass
        finally:
            self.event_bus.unsubscribe("sound_event", queue)

    async def _save_clip(self, event: Event) -> None:
        """Grab audio from ring buffer and save as WAV."""
        samples = self.ring_buffer.read_latest(self.duration_samples)

        # Skip if buffer is nearly empty
        if self.ring_buffer.available_samples < self.duration_samples // 4:
            logger.debug("Not enough audio in buffer, skipping recording")
            return

        event_type = event.data.get("event", "unknown")
        confidence = event.data.get("confidence", 0.0)
        dt = datetime.fromtimestamp(event.timestamp, tz=timezone.utc)
        timestamp_str = dt.strftime("%Y%m%d_%H%M%S")

        filename = f"{timestamp_str}_{event_type}_{confidence:.2f}.wav"
        filepath = self.storage_path / filename

        # Convert float32 [-1, 1] to int16 for WAV
        audio_int16 = np.clip(samples * 32767, -32768, 32767).astype(np.int16)

        # Write in a thread to avoid blocking the event loop
        loop = asyncio.get_event_loop()
        await loop.run_in_executor(
            None, wavfile.write, str(filepath), self.sample_rate, audio_int16
        )

        file_size = filepath.stat().st_size
        logger.info("Saved recording: %s (%d bytes)", filename, file_size)

        # Publish event so dashboard knows about the recording
        await self.event_bus.publish(Event(
            event_type="recording_saved",
            timestamp=time.time(),
            data={
                "filename": filename,
                "event_type": event_type,
                "confidence": confidence,
                "duration_seconds": self.config.recording.duration_seconds,
                "size_bytes": file_size,
            },
        ))

        # Enforce max files limit
        await self._enforce_max_files()

    async def _enforce_max_files(self) -> None:
        """Delete oldest recordings if we exceed max_files."""
        loop = asyncio.get_event_loop()
        files = await loop.run_in_executor(None, self._list_recordings_sorted)

        while len(files) > self.max_files:
            oldest = files.pop(0)
            oldest.unlink()
            logger.info("Deleted old recording: %s", oldest.name)

    def _list_recordings_sorted(self) -> list[Path]:
        """List WAV files sorted by modification time (oldest first)."""
        return sorted(self.storage_path.glob("*.wav"), key=lambda p: p.stat().st_mtime)
