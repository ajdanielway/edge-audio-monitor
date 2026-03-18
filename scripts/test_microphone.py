#!/usr/bin/env python3
"""Quick microphone test — captures 3 seconds of audio and displays levels."""

import numpy as np
import sounddevice as sd

SAMPLE_RATE = 16000
DURATION = 3.0

print(f"Recording {DURATION}s of audio at {SAMPLE_RATE} Hz...")
print(f"Available devices:\n{sd.query_devices()}\n")

audio = sd.rec(
    int(DURATION * SAMPLE_RATE),
    samplerate=SAMPLE_RATE,
    channels=1,
    dtype="float32",
)
sd.wait()

samples = audio[:, 0]
rms = np.sqrt(np.mean(samples**2))
peak = np.max(np.abs(samples))
db_rms = 20 * np.log10(rms) if rms > 0 else -100
db_peak = 20 * np.log10(peak) if peak > 0 else -100

print(f"Samples captured: {len(samples)}")
print(f"RMS level:  {db_rms:.1f} dBFS")
print(f"Peak level: {db_peak:.1f} dBFS")
print(f"Sample range: [{samples.min():.4f}, {samples.max():.4f}]")
print("\nMicrophone is working!" if peak > 0.001 else "\nWARNING: Very low signal — check mic connection")
