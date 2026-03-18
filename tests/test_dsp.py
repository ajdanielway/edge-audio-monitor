"""Tests for DSP utilities."""

import numpy as np
import pytest

from edge.audio.dsp import (
    compute_db,
    compute_fft,
    compute_mfcc,
    compute_mel_spectrogram,
    compute_peak_db,
)

SAMPLE_RATE = 16000


def _sine_wave(freq: float, duration: float, sr: int = SAMPLE_RATE) -> np.ndarray:
    """Generate a sine wave."""
    t = np.arange(int(sr * duration)) / sr
    return (0.5 * np.sin(2 * np.pi * freq * t)).astype(np.float32)


class TestComputeDb:
    def test_silence_returns_negative_100(self):
        silence = np.zeros(1000, dtype=np.float32)
        assert compute_db(silence) == -100.0

    def test_full_scale_sine_near_zero(self):
        # Full-scale sine RMS is 1/sqrt(2) ≈ -3.01 dBFS
        t = np.arange(16000) / 16000
        full_scale = np.sin(2 * np.pi * 440 * t).astype(np.float32)
        db = compute_db(full_scale)
        assert -3.5 < db < -2.5

    def test_quieter_signal_is_more_negative(self):
        loud = _sine_wave(440, 0.1) * 0.5
        quiet = _sine_wave(440, 0.1) * 0.1
        assert compute_db(loud) > compute_db(quiet)


class TestComputePeakDb:
    def test_peak_of_half_scale(self):
        samples = np.array([0.0, 0.5, -0.3], dtype=np.float32)
        peak = compute_peak_db(samples)
        expected = 20 * np.log10(0.5)
        assert abs(peak - expected) < 0.01


class TestComputeFFT:
    def test_output_shapes(self):
        samples = _sine_wave(1000, 0.5)
        freqs, mags = compute_fft(samples, SAMPLE_RATE, n_fft=2048)
        assert len(freqs) == 1025  # n_fft/2 + 1
        assert len(mags) == 1025

    def test_peak_at_correct_frequency(self):
        samples = _sine_wave(1000, 0.5)
        freqs, mags = compute_fft(samples, SAMPLE_RATE, n_fft=2048)
        peak_idx = np.argmax(mags)
        peak_freq = freqs[peak_idx]
        assert abs(peak_freq - 1000) < 20  # within ~20 Hz


class TestMelSpectrogram:
    def test_output_shape(self):
        samples = _sine_wave(440, 1.0)
        mel = compute_mel_spectrogram(samples, SAMPLE_RATE, n_mels=64, n_fft=1024, hop_length=160)
        expected_frames = 1 + (len(samples) - 1024) // 160
        assert mel.shape == (expected_frames, 64)

    def test_short_audio_returns_at_least_one_frame(self):
        short = np.zeros(512, dtype=np.float32)
        mel = compute_mel_spectrogram(short, SAMPLE_RATE, n_fft=1024)
        assert mel.shape[0] >= 1


class TestMFCC:
    def test_output_shape(self):
        samples = _sine_wave(440, 1.0)
        mfccs = compute_mfcc(samples, SAMPLE_RATE, n_mfcc=13, n_mels=64)
        expected_frames = 1 + (len(samples) - 1024) // 160
        assert mfccs.shape == (expected_frames, 13)

    def test_dtype_is_float32(self):
        samples = _sine_wave(440, 0.5)
        mfccs = compute_mfcc(samples, SAMPLE_RATE)
        assert mfccs.dtype == np.float32
