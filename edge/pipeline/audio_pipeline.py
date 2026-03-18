"""Central audio processing pipeline orchestrator."""

from __future__ import annotations

import asyncio
import logging
import time

import numpy as np

from edge.audio.capture import AudioCapture
from edge.audio.dsp import compute_db, compute_fft, compute_peak_db
from edge.audio.ring_buffer import RingBuffer
from edge.classification.confidence import ConfidenceEvaluator
from edge.classification.event_mapper import EventMapper
from edge.classification.yamnet_classifier import YAMNET_INPUT_SAMPLES, YAMNetClassifier
from edge.config import AppConfig
from edge.pipeline.event_bus import Event, EventBus

logger = logging.getLogger(__name__)


class AudioPipeline:
    """Orchestrates audio capture, analysis, classification, and event dispatch.

    Three concurrent consumers read from the shared ring buffer:
    1. Dashboard consumer (50ms) — dB levels + FFT spectrum
    2. Classification consumer (480ms) — YAMNet inference + event mapping
    3. Wake word consumer (80ms) — openWakeWord (if enabled)
    """

    def __init__(self, config: AppConfig, event_bus: EventBus):
        self.config = config
        self.event_bus = event_bus

        # Audio components
        self.ring_buffer = RingBuffer(
            capacity_seconds=config.audio.buffer_seconds,
            sample_rate=config.audio.sample_rate,
        )
        self.capture = AudioCapture(config.audio, self.ring_buffer)

        # Classification components
        self.classifier: YAMNetClassifier | None = None
        self.event_mapper = EventMapper(
            confidence_threshold=config.classification.confidence_threshold
        )
        self.confidence_eval = ConfidenceEvaluator(
            ambiguity_low=config.classification.ambiguity_range[0],
            ambiguity_high=config.classification.ambiguity_range[1],
        )

        self._running = False
        self._tasks: list[asyncio.Task] = []

    def _load_classifier(self) -> None:
        """Load YAMNet model (may take a few seconds on Pi)."""
        try:
            self.classifier = YAMNetClassifier(
                model_path=self.config.classification.model_path,
                class_map_path=self.config.classification.class_map_path,
            )
            logger.info("YAMNet classifier loaded")
        except Exception as e:
            logger.error("Failed to load YAMNet classifier: %s", e)
            logger.info("Running in audio-level-only mode (no classification)")
            self.classifier = None

    async def start(self) -> None:
        """Start the audio pipeline."""
        logger.info("Starting audio pipeline...")
        self._load_classifier()
        self.capture.start()
        self._running = True

        # Launch consumer tasks
        self._tasks = [
            asyncio.create_task(self._dashboard_consumer(), name="dashboard_consumer"),
            asyncio.create_task(self._classification_consumer(), name="classification_consumer"),
        ]
        logger.info("Audio pipeline started with %d consumers", len(self._tasks))

    async def stop(self) -> None:
        """Stop the pipeline and all consumers."""
        self._running = False
        self.capture.stop()
        for task in self._tasks:
            task.cancel()
        if self._tasks:
            await asyncio.gather(*self._tasks, return_exceptions=True)
        self._tasks.clear()
        logger.info("Audio pipeline stopped")

    async def _dashboard_consumer(self) -> None:
        """Push dB levels and FFT spectrum to the dashboard at ~50ms intervals."""
        interval = self.config.dashboard.websocket_push_interval_ms / 1000.0
        n_fft = 2048
        sr = self.config.audio.sample_rate

        while self._running:
            try:
                samples = self.ring_buffer.read_latest(n_fft)
                if self.ring_buffer.available_samples < n_fft // 4:
                    await asyncio.sleep(interval)
                    continue

                db = compute_db(samples)
                peak_db = compute_peak_db(samples)
                now = time.time()

                await self.event_bus.publish(Event(
                    event_type="audio_level",
                    timestamp=now,
                    data={"db": round(db, 1), "peak_db": round(peak_db, 1)},
                ))

                freqs, mags = compute_fft(samples, sr, n_fft=n_fft)
                # Downsample spectrum for bandwidth (send every 4th bin)
                await self.event_bus.publish(Event(
                    event_type="fft_spectrum",
                    timestamp=now,
                    data={
                        "frequencies": freqs[::4].tolist(),
                        "magnitudes": mags[::4].tolist(),
                    },
                ))

                await asyncio.sleep(interval)
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error("Dashboard consumer error: %s", e)
                await asyncio.sleep(interval)

    async def _classification_consumer(self) -> None:
        """Run YAMNet classification at ~480ms intervals."""
        interval = self.config.classification.inference_interval_ms / 1000.0

        while self._running:
            try:
                if self.classifier is None:
                    await asyncio.sleep(1.0)
                    continue

                samples = self.ring_buffer.read_latest(YAMNET_INPUT_SAMPLES)
                if self.ring_buffer.available_samples < YAMNET_INPUT_SAMPLES // 2:
                    await asyncio.sleep(interval)
                    continue

                # Run inference in a thread to avoid blocking the event loop
                loop = asyncio.get_event_loop()
                scores = await loop.run_in_executor(
                    None, self.classifier.get_raw_scores, samples
                )

                # Map to target events
                top_event = self.event_mapper.get_top_event(scores)
                decision = self.confidence_eval.evaluate(top_event)

                now = time.time()

                if top_event is not None:
                    await self.event_bus.publish(Event(
                        event_type="classification",
                        timestamp=now,
                        data={
                            "event": top_event.event_type,
                            "confidence": round(top_event.confidence, 3),
                            "level": decision.level.value,
                            "should_escalate": decision.should_escalate,
                        },
                    ))

                    if decision.level.value == "high":
                        await self.event_bus.publish(Event(
                            event_type="sound_event",
                            timestamp=now,
                            data={
                                "event": top_event.event_type,
                                "confidence": round(top_event.confidence, 3),
                                "source": "local",
                            },
                        ))

                    if decision.should_escalate:
                        await self.event_bus.publish(Event(
                            event_type="escalate_to_cloud",
                            timestamp=now,
                            data={
                                "event": top_event.event_type,
                                "confidence": round(top_event.confidence, 3),
                                "samples_length": len(samples),
                            },
                        ))

                await asyncio.sleep(interval)
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error("Classification consumer error: %s", e)
                await asyncio.sleep(interval)
