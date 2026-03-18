"""Digital signal processing utilities for audio analysis."""

from __future__ import annotations

import numpy as np
from scipy import signal as scipy_signal
from scipy.fft import rfft, rfftfreq


def compute_db(samples: np.ndarray, ref: float = 1.0) -> float:
    """Compute RMS level in dBFS.

    Args:
        samples: Audio samples (float32, range [-1, 1]).
        ref: Reference value (1.0 for full-scale).

    Returns:
        dB level (negative values; 0 dBFS = maximum).
        Returns -100.0 for silence.
    """
    rms = np.sqrt(np.mean(samples**2))
    if rms < 1e-10:
        return -100.0
    return float(20.0 * np.log10(rms / ref))


def compute_peak_db(samples: np.ndarray, ref: float = 1.0) -> float:
    """Compute peak level in dBFS."""
    peak = np.max(np.abs(samples))
    if peak < 1e-10:
        return -100.0
    return float(20.0 * np.log10(peak / ref))


def compute_fft(
    samples: np.ndarray,
    sample_rate: int,
    n_fft: int = 2048,
) -> tuple[np.ndarray, np.ndarray]:
    """Compute FFT magnitude spectrum.

    Args:
        samples: Audio samples.
        sample_rate: Sample rate in Hz.
        n_fft: FFT size.

    Returns:
        (frequencies, magnitudes) arrays.
    """
    # Apply Hann window
    windowed = samples[:n_fft] * scipy_signal.windows.hann(min(len(samples), n_fft))
    spectrum = rfft(windowed, n=n_fft)
    magnitudes = np.abs(spectrum) / n_fft
    frequencies = rfftfreq(n_fft, d=1.0 / sample_rate)
    return frequencies.astype(np.float32), magnitudes.astype(np.float32)


def _mel_filterbank(
    n_mels: int, n_fft: int, sample_rate: int, f_min: float = 0.0, f_max: float | None = None
) -> np.ndarray:
    """Create a mel-scale filterbank matrix."""
    if f_max is None:
        f_max = sample_rate / 2.0

    def hz_to_mel(hz):
        return 2595.0 * np.log10(1.0 + hz / 700.0)

    def mel_to_hz(mel):
        return 700.0 * (10.0 ** (mel / 2595.0) - 1.0)

    mel_min = hz_to_mel(f_min)
    mel_max = hz_to_mel(f_max)
    mel_points = np.linspace(mel_min, mel_max, n_mels + 2)
    hz_points = mel_to_hz(mel_points)
    bin_points = np.floor((n_fft + 1) * hz_points / sample_rate).astype(int)

    filterbank = np.zeros((n_mels, n_fft // 2 + 1), dtype=np.float32)
    for i in range(n_mels):
        left = bin_points[i]
        center = bin_points[i + 1]
        right = bin_points[i + 2]
        for j in range(left, center):
            if center != left:
                filterbank[i, j] = (j - left) / (center - left)
        for j in range(center, right):
            if right != center:
                filterbank[i, j] = (right - j) / (right - center)

    return filterbank


def compute_mel_spectrogram(
    samples: np.ndarray,
    sample_rate: int,
    n_mels: int = 64,
    n_fft: int = 1024,
    hop_length: int = 160,
    f_min: float = 125.0,
    f_max: float = 7500.0,
) -> np.ndarray:
    """Compute mel spectrogram.

    Args:
        samples: Audio samples.
        sample_rate: Sample rate in Hz.
        n_mels: Number of mel bands.
        n_fft: FFT window size.
        hop_length: Hop between frames.
        f_min: Minimum frequency for mel bands.
        f_max: Maximum frequency for mel bands.

    Returns:
        Mel spectrogram array of shape (n_frames, n_mels).
    """
    # Compute STFT
    window = scipy_signal.windows.hann(n_fft, sym=False)
    n_frames = 1 + (len(samples) - n_fft) // hop_length
    if n_frames <= 0:
        return np.zeros((1, n_mels), dtype=np.float32)

    frames = np.zeros((n_frames, n_fft), dtype=np.float32)
    for i in range(n_frames):
        start = i * hop_length
        frames[i] = samples[start : start + n_fft] * window

    # FFT of each frame
    spectra = np.abs(rfft(frames, n=n_fft, axis=1)) ** 2

    # Apply mel filterbank
    mel_basis = _mel_filterbank(n_mels, n_fft, sample_rate, f_min, f_max)
    mel_spec = spectra @ mel_basis.T

    # Log scale
    mel_spec = np.log(np.maximum(mel_spec, 1e-10))

    return mel_spec.astype(np.float32)


def compute_mfcc(
    samples: np.ndarray,
    sample_rate: int,
    n_mfcc: int = 13,
    n_mels: int = 64,
    n_fft: int = 1024,
    hop_length: int = 160,
) -> np.ndarray:
    """Compute Mel-frequency cepstral coefficients.

    Args:
        samples: Audio samples.
        sample_rate: Sample rate in Hz.
        n_mfcc: Number of MFCCs to return.
        n_mels: Number of mel bands.
        n_fft: FFT window size.
        hop_length: Hop between frames.

    Returns:
        MFCC array of shape (n_frames, n_mfcc).
    """
    mel_spec = compute_mel_spectrogram(samples, sample_rate, n_mels, n_fft, hop_length)
    # DCT-II to get cepstral coefficients
    from scipy.fft import dct
    mfccs = dct(mel_spec, type=2, axis=1, norm="ortho")[:, :n_mfcc]
    return mfccs.astype(np.float32)
