"""WebSocket endpoint for real-time dashboard updates."""

from __future__ import annotations

import asyncio
import json
import logging

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from edge.pipeline.event_bus import Event, EventBus

logger = logging.getLogger(__name__)
router = APIRouter()

# Global reference set by the app startup
_event_bus: EventBus | None = None


def set_event_bus(bus: EventBus) -> None:
    """Set the event bus reference for WebSocket handlers."""
    global _event_bus
    _event_bus = bus


@router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket) -> None:
    """Stream real-time audio data to the dashboard."""
    await websocket.accept()
    logger.info("Dashboard client connected")

    if _event_bus is None:
        await websocket.close(code=1011, reason="Event bus not initialized")
        return

    # Subscribe to all relevant event types
    queues = {
        "audio_level": _event_bus.subscribe("audio_level"),
        "fft_spectrum": _event_bus.subscribe("fft_spectrum"),
        "sound_event": _event_bus.subscribe("sound_event"),
        "classification": _event_bus.subscribe("classification"),
        "alert": _event_bus.subscribe("alert"),
        "recording_saved": _event_bus.subscribe("recording_saved"),
    }

    pending_tasks: set[asyncio.Task] = set()
    try:
        while True:
            # Create tasks for any queue that doesn't already have a pending task
            if not pending_tasks:
                pending_tasks = {
                    asyncio.create_task(q.get(), name=name)
                    for name, q in queues.items()
                }

            done, pending_tasks = await asyncio.wait(
                pending_tasks,
                return_when=asyncio.FIRST_COMPLETED,
            )
            for task in done:
                event: Event = task.result()
                message = {
                    "type": event.event_type,
                    "timestamp": event.timestamp,
                    "data": event.data,
                }
                await websocket.send_text(json.dumps(message))
                # Re-subscribe the completed queue
                name = task.get_name()
                if name in queues:
                    pending_tasks.add(asyncio.create_task(queues[name].get(), name=name))
    except WebSocketDisconnect:
        logger.info("Dashboard client disconnected")
    except Exception as e:
        logger.error("WebSocket error: %s", e)
    finally:
        # Cancel all pending queue tasks
        for task in pending_tasks:
            task.cancel()
        # Clean up subscriptions
        for event_type, q in queues.items():
            _event_bus.unsubscribe(event_type, q)
