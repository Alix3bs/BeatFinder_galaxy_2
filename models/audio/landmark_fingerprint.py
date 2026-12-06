"""Time-aligned spectral-landmark fingerprints for BeatFinder.

Experimental audio matching feature. The legacy v1 signature is left intact.
This module uses the project's existing 16 kHz mono decoder and NumPy.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from .io import load_audio_mono

SAMPLE_RATE = 16_000
FFT_SIZE = 2048
HOP_SIZE = 512
PEAK_NEIGHBORHOOD = 5
PEAKS_PER_FRAME = 5
MIN_PEAK_DISTANCE_BINS = 5
FANOUT = 8
MIN_PAIR_DELTA_FRAMES = 2
MAX_PAIR_DELTA_FRAMES = 75


@dataclass(frozen=True)
class Landmark:
    hash: str
    frame: int


@dataclass(frozen=True)
class LandmarkMatch:
    votes: int
    offset_frames: int
    coverage: float
    distinct_hashes: int


def fingerprint_file(path: str | Path) -> list[Landmark]:
    samples, rate = load_audio_mono(path, target_sample_rate=SAMPLE_RATE)
    return fingerprint_samples(samples, sample_rate=rate)


def fingerprint_samples(samples: np.ndarray, sample_rate: int = SAMPLE_RATE) -> list[Landmark]:
    if sample_rate != SAMPLE_RATE:
        raise ValueError(f"Expected {SAMPLE_RATE} Hz mono audio")
    samples = np.asarray(samples, dtype=np.float32).reshape(-1)
    if samples.size < FFT_SIZE or not np.all(np.isfinite(samples)) or not np.any(np.abs(samples) > 1e-6):
        return []
    samples = samples / np.max(np.abs(samples))
    starts = range(0, samples.size - FFT_SIZE + 1, HOP_SIZE)
    frames = np.stack([samples[i:i + FFT_SIZE] for i in starts])
    spectrogram = np.log1p(np.abs(np.fft.rfft(frames * np.hanning(FFT_SIZE), axis=1)))
    # Restrict analysis to approximately 125 Hz through 6 kHz.
    min_bin = 16
    max_bin = min(768, spectrogram.shape[1] - 1)
    peaks: list[tuple[int, int]] = []
    for frame_idx, spectrum in enumerate(spectrogram):
        candidates = np.argsort(spectrum[min_bin:max_bin])[-24:] + min_bin
        selected: list[int] = []
        for bin_idx in sorted(candidates, key=lambda k: float(spectrum[k]), reverse=True):
            if all(abs(int(bin_idx) - other) >= MIN_PEAK_DISTANCE_BINS for other in selected):
                selected.append(int(bin_idx))
            if len(selected) == PEAKS_PER_FRAME:
                break
        peaks.extend((frame_idx, freq) for freq in sorted(selected))
    landmarks: list[Landmark] = []
    for i, (start_frame, start_bin) in enumerate(peaks):
        paired = 0
        for j in range(i + 1, len(peaks)):
            end_frame, end_bin = peaks[j]
            delta = end_frame - start_frame
            if delta > MAX_PAIR_DELTA_FRAMES:
                break
            if delta < MIN_PAIR_DELTA_FRAMES:
                continue
            landmarks.append(Landmark(f"{start_bin}:{end_bin}:{delta}", start_frame))
            paired += 1
            if paired >= FANOUT:
                break
    return landmarks


def match_landmarks(query: list[Landmark], reference: list[Landmark]) -> LandmarkMatch:
    """Vote for a consistent query-to-reference temporal offset.

    A high vote count is candidate evidence, not a calibrated probability.
    """
    if not query or not reference:
        return LandmarkMatch(0, 0, 0.0, 0)
    lookup: dict[str, list[int]] = defaultdict(list)
    for item in reference:
        lookup[item.hash].append(item.frame)
    offsets: Counter[int] = Counter()
    supported: dict[int, set[str]] = defaultdict(set)
    for item in query:
        for reference_frame in lookup.get(item.hash, []):
            offset = reference_frame - item.frame
            offsets[offset] += 1
            supported[offset].add(item.hash)
    if not offsets:
        return LandmarkMatch(0, 0, 0.0, 0)
    offset, votes = offsets.most_common(1)[0]
    coverage = min(1.0, len(supported[offset]) / max(len({p.hash for p in query}), 1))
    return LandmarkMatch(votes, offset, coverage, len(supported[offset]))
