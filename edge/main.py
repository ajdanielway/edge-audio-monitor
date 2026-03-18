"""Edge Audio Monitor — main entry point."""

from __future__ import annotations

import asyncio
import logging
import signal
import sys

import uvicorn

from pathlib import Path

from dashboard.routes.api import set_app_state
from dashboard.routes.recordings import set_recordings_path
from dashboard.routes.ws import set_event_bus
from dashboard.server import create_dashboard_app
from edge.alerts.alert_manager import AlertManager
from edge.config import load_config
from edge.pipeline.audio_pipeline import AudioPipeline
from edge.pipeline.event_bus import EventBus
from edge.recording.event_recorder import EventRecorder

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("edge")


async def run() -> None:
    """Start all components and run until interrupted."""
    config = load_config()
    event_bus = EventBus()

    # Initialize pipeline
    pipeline = AudioPipeline(config, event_bus)
    alert_manager = AlertManager(config, event_bus)
    event_recorder = EventRecorder(config, event_bus, pipeline.ring_buffer)

    # Wire dashboard to pipeline's event bus
    set_event_bus(event_bus)
    set_app_state(config, alert_manager, pipeline)
    set_recordings_path(Path(config.recording.storage_path))

    # Create dashboard app
    app = create_dashboard_app()

    # Start pipeline, alerts, and recorder
    await pipeline.start()
    await alert_manager.start()
    await event_recorder.start()

    logger.info(
        "Dashboard available at http://%s:%d",
        config.dashboard.host,
        config.dashboard.port,
    )

    # Run uvicorn in-process
    uvi_config = uvicorn.Config(
        app,
        host=config.dashboard.host,
        port=config.dashboard.port,
        log_level="warning",
    )
    server = uvicorn.Server(uvi_config)

    # Handle shutdown signals
    shutdown_event = asyncio.Event()

    def signal_handler():
        logger.info("Shutdown signal received")
        shutdown_event.set()

    loop = asyncio.get_event_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        loop.add_signal_handler(sig, signal_handler)

    # Run server and wait for shutdown
    server_task = asyncio.create_task(server.serve())

    await shutdown_event.wait()

    # Graceful shutdown
    logger.info("Shutting down...")
    server.should_exit = True
    await server_task
    await event_recorder.stop()
    await alert_manager.stop()
    await pipeline.stop()
    logger.info("Shutdown complete")


def main():
    try:
        asyncio.run(run())
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
