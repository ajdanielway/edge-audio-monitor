"""HTTP client for sending features to the cloud server."""

from __future__ import annotations

import asyncio
import logging
import time

import httpx

from edge.cloud_client.feature_extractor import CompactFeatures
from edge.config import CloudConfig

logger = logging.getLogger(__name__)


class FeatureSender:
    """Sends compact audio features to the cloud analysis endpoint."""

    def __init__(self, config: CloudConfig, device_id: str = "edge-001"):
        self.config = config
        self.device_id = device_id
        self._client: httpx.AsyncClient | None = None

    async def start(self) -> None:
        """Initialize the HTTP client."""
        if not self.config.enabled or not self.config.url:
            logger.info("Cloud client disabled")
            return
        self._client = httpx.AsyncClient(
            base_url=self.config.url,
            timeout=self.config.timeout_seconds,
            headers={"Authorization": f"Bearer {self.config.api_key}"} if self.config.api_key else {},
        )
        logger.info("Cloud client initialized: %s", self.config.url)

    async def stop(self) -> None:
        """Close the HTTP client."""
        if self._client:
            await self._client.aclose()
            self._client = None

    async def send(
        self,
        features: CompactFeatures,
        local_prediction: str,
        local_confidence: float,
    ) -> dict | None:
        """Send features to the cloud for analysis.

        Returns the cloud's analysis result, or None on failure.
        """
        if self._client is None:
            return None

        payload = {
            "device_id": self.device_id,
            "timestamp": time.time(),
            "local_prediction": {
                "event": local_prediction,
                "confidence": local_confidence,
            },
            **features.to_dict(),
        }

        for attempt in range(self.config.retry_count):
            try:
                response = await self._client.post("/api/v1/analyze", json=payload)
                response.raise_for_status()
                return response.json()
            except httpx.HTTPStatusError as e:
                logger.warning("Cloud API error (attempt %d): %s", attempt + 1, e)
            except httpx.RequestError as e:
                logger.warning("Cloud request failed (attempt %d): %s", attempt + 1, e)

            if attempt < self.config.retry_count - 1:
                await asyncio.sleep(1.0 * (attempt + 1))

        logger.error("All cloud retries exhausted")
        return None
