"""Lightweight in-process pub/sub event bus."""

from __future__ import annotations

import asyncio
import logging
import time
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any

logger = logging.getLogger(__name__)


@dataclass
class Event:
    event_type: str
    timestamp: float = field(default_factory=time.time)
    data: dict[str, Any] = field(default_factory=dict)


class EventBus:
    """Async pub/sub event bus for decoupled component communication."""

    def __init__(self):
        self._subscribers: dict[str, list[asyncio.Queue]] = defaultdict(list)

    def subscribe(self, event_type: str, maxsize: int = 100) -> asyncio.Queue:
        """Subscribe to events of a given type.

        Returns an asyncio.Queue that will receive Event objects.
        """
        q: asyncio.Queue = asyncio.Queue(maxsize=maxsize)
        self._subscribers[event_type].append(q)
        return q

    def unsubscribe(self, event_type: str, queue: asyncio.Queue) -> None:
        """Remove a subscriber queue."""
        if event_type in self._subscribers:
            self._subscribers[event_type] = [
                q for q in self._subscribers[event_type] if q is not queue
            ]

    async def publish(self, event: Event) -> None:
        """Publish an event to all subscribers of its type."""
        for q in self._subscribers.get(event.event_type, []):
            try:
                q.put_nowait(event)
            except asyncio.QueueFull:
                # Drop oldest to make room
                try:
                    q.get_nowait()
                except asyncio.QueueEmpty:
                    pass
                try:
                    q.put_nowait(event)
                except asyncio.QueueFull:
                    logger.warning("Failed to publish %s event — queue full", event.event_type)

    def publish_sync(self, event: Event) -> None:
        """Publish from a synchronous context (e.g., audio callback thread).

        Uses put_nowait, so no awaiting is needed.
        """
        for q in self._subscribers.get(event.event_type, []):
            try:
                q.put_nowait(event)
            except asyncio.QueueFull:
                try:
                    q.get_nowait()
                except asyncio.QueueEmpty:
                    pass
                try:
                    q.put_nowait(event)
                except asyncio.QueueFull:
                    pass
