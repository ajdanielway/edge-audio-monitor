"""Extract compact audio features for cloud transmission."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from edge.audio.dsp import compute_mfcc


@dataclass
class CompactFeatures:
    """Compact audio feature representation for cloud transmission.

    ~5 KB total — dramatically smaller than raw audio (32 KB/sec),
    and cannot be reconstructed back to intelligible audio (privacy).
    """
    mfcc_matrix: list[list[float]]  # (n_frames, n_mfcc)
    mfcc_stats: dict[str, list[float]]  # mean, std, min, max per coefficient
    audio_duration_seconds: float
    sample_rate: int

    def to_dict(self) -> dict:
        return {
            "mfcc_matrix": self.mfcc_matrix,
            "mfcc_stats": self.mfcc_stats,
            "audio_duration_seconds": self.audio_duration_seconds,
            "sample_rate": self.sample_rate,
        }


class FeatureExtractor:
    """Extracts compact MFCC features from audio for cloud transmission."""

    def __init__(self, n_mfcc: int = 13, sample_rate: int = 16000):
        self.n_mfcc = n_mfcc
        self.sample_rate = sample_rate

    def extract(self, audio_samples: np.ndarray) -> CompactFeatures:
        """Extract MFCCs and summary statistics.

        Args:
            audio_samples: Float32 audio samples at self.sample_rate.

        Returns:
            CompactFeatures with MFCC matrix and stats.
        """
        mfccs = compute_mfcc(
            audio_samples,
            self.sample_rate,
            n_mfcc=self.n_mfcc,
        )

        stats = {
            "mean": np.mean(mfccs, axis=0).tolist(),
            "std": np.std(mfccs, axis=0).tolist(),
            "min": np.min(mfccs, axis=0).tolist(),
            "max": np.max(mfccs, axis=0).tolist(),
        }

        return CompactFeatures(
            mfcc_matrix=mfccs.tolist(),
            mfcc_stats=stats,
            audio_duration_seconds=len(audio_samples) / self.sample_rate,
            sample_rate=self.sample_rate,
        )
