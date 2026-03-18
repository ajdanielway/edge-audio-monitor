"""Thread-safe circular buffer for audio samples."""

from __future__ import annotations

import threading

import numpy as np


class RingBuffer:
    """A fixed-capacity circular buffer backed by a NumPy array.

    Supports concurrent writes from the audio callback thread and
    reads from multiple consumer threads/tasks.
    """

    def __init__(self, capacity_seconds: float, sample_rate: int):
        self.capacity = int(capacity_seconds * sample_rate)
        self.sample_rate = sample_rate
        self.buffer = np.zeros(self.capacity, dtype=np.float32)
        self.write_pos = 0
        self.total_written = 0
        self._lock = threading.Lock()

    def write(self, data: np.ndarray) -> None:
        """Write audio samples into the buffer, wrapping around if needed."""
        n = len(data)
        if n == 0:
            return

        with self._lock:
            if n >= self.capacity:
                # Data larger than buffer — keep only the last capacity samples
                self.buffer[:] = data[-self.capacity:]
                self.write_pos = 0
                self.total_written += n
                return

            end_pos = self.write_pos + n
            if end_pos <= self.capacity:
                self.buffer[self.write_pos:end_pos] = data
            else:
                # Wrap around
                first_chunk = self.capacity - self.write_pos
                self.buffer[self.write_pos:] = data[:first_chunk]
                self.buffer[:n - first_chunk] = data[first_chunk:]

            self.write_pos = end_pos % self.capacity
            self.total_written += n

    def read_latest(self, num_samples: int) -> np.ndarray:
        """Read the most recent num_samples without consuming them.

        Returns a copy of the data. If fewer samples have been written
        than requested, returns what's available (zero-padded at the start).
        """
        with self._lock:
            available = min(num_samples, self.total_written, self.capacity)
            if available == 0:
                return np.zeros(num_samples, dtype=np.float32)

            result = np.zeros(num_samples, dtype=np.float32)
            start = (self.write_pos - available) % self.capacity

            if start < self.write_pos:
                result[num_samples - available:] = self.buffer[start:self.write_pos]
            else:
                first_chunk = self.capacity - start
                if first_chunk >= available:
                    result[num_samples - available:] = self.buffer[start:start + available]
                else:
                    result[num_samples - available:num_samples - available + first_chunk] = (
                        self.buffer[start:]
                    )
                    result[num_samples - available + first_chunk:] = (
                        self.buffer[:available - first_chunk]
                    )

            return result

    @property
    def available_samples(self) -> int:
        """Number of valid samples currently in the buffer."""
        return min(self.total_written, self.capacity)
