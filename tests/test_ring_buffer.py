"""Tests for the ring buffer."""

import numpy as np
import pytest

from edge.audio.ring_buffer import RingBuffer


def test_basic_write_and_read():
    buf = RingBuffer(capacity_seconds=1.0, sample_rate=100)
    data = np.arange(50, dtype=np.float32)
    buf.write(data)
    result = buf.read_latest(50)
    np.testing.assert_array_almost_equal(result, data)


def test_read_latest_fewer_than_available():
    buf = RingBuffer(capacity_seconds=1.0, sample_rate=100)
    data = np.arange(80, dtype=np.float32)
    buf.write(data)
    result = buf.read_latest(30)
    np.testing.assert_array_almost_equal(result, data[50:80])


def test_read_more_than_written_zero_pads():
    buf = RingBuffer(capacity_seconds=1.0, sample_rate=100)
    data = np.ones(20, dtype=np.float32)
    buf.write(data)
    result = buf.read_latest(50)
    assert result.shape == (50,)
    # First 30 should be zero-padded
    np.testing.assert_array_equal(result[:30], 0.0)
    np.testing.assert_array_equal(result[30:], 1.0)


def test_wraparound():
    buf = RingBuffer(capacity_seconds=1.0, sample_rate=100)  # capacity = 100
    # Write 80 samples
    buf.write(np.ones(80, dtype=np.float32))
    # Write 40 more — wraps around
    buf.write(np.full(40, 2.0, dtype=np.float32))
    # Latest 40 should be 2.0
    result = buf.read_latest(40)
    np.testing.assert_array_equal(result, 2.0)
    # Latest 100 should be 60 ones then 40 twos
    result = buf.read_latest(100)
    np.testing.assert_array_equal(result[:60], 1.0)
    np.testing.assert_array_equal(result[60:], 2.0)


def test_overwrite_full_buffer():
    buf = RingBuffer(capacity_seconds=1.0, sample_rate=100)  # capacity = 100
    # Write more than capacity
    data = np.arange(150, dtype=np.float32)
    buf.write(data)
    result = buf.read_latest(100)
    np.testing.assert_array_almost_equal(result, data[50:150])


def test_empty_buffer():
    buf = RingBuffer(capacity_seconds=1.0, sample_rate=100)
    result = buf.read_latest(50)
    np.testing.assert_array_equal(result, 0.0)


def test_available_samples():
    buf = RingBuffer(capacity_seconds=1.0, sample_rate=100)
    assert buf.available_samples == 0
    buf.write(np.ones(30, dtype=np.float32))
    assert buf.available_samples == 30
    buf.write(np.ones(80, dtype=np.float32))
    assert buf.available_samples == 100  # capped at capacity


def test_multiple_small_writes():
    buf = RingBuffer(capacity_seconds=1.0, sample_rate=100)
    for i in range(10):
        buf.write(np.full(10, float(i), dtype=np.float32))
    result = buf.read_latest(100)
    for i in range(10):
        np.testing.assert_array_equal(result[i * 10 : (i + 1) * 10], float(i))
