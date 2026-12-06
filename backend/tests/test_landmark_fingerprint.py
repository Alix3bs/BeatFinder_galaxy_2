from __future__ import annotations

import unittest

import numpy as np

from models.audio.landmark_fingerprint import (
    SAMPLE_RATE,
    fingerprint_samples,
    match_landmarks,
)


def musical_signal(seconds: float = 4.0) -> np.ndarray:
    t = np.arange(int(seconds * SAMPLE_RATE), dtype=np.float32) / SAMPLE_RATE
    tone = 0.25 * np.sin(2 * np.pi * (220.0 * t + 30.0 * t * t))
    pulses = (np.mod(t, 0.25) < 0.035).astype(np.float32)
    return (tone + 0.45 * pulses * np.sin(2 * np.pi * 550.0 * t)).astype(np.float32)


class LandmarkFingerprintTests(unittest.TestCase):
    def test_empty_and_silent_signal(self) -> None:
        self.assertEqual(fingerprint_samples(np.array([], dtype=np.float32)), [])
        self.assertEqual(fingerprint_samples(np.zeros(SAMPLE_RATE, dtype=np.float32)), [])

    def test_self_match_has_zero_offset(self) -> None:
        fingerprint = fingerprint_samples(musical_signal())
        self.assertTrue(fingerprint)
        match = match_landmarks(fingerprint, fingerprint)
        self.assertGreater(match.votes, 0)
        self.assertEqual(match.offset_frames, 0)
        self.assertGreater(match.coverage, 0.0)

    def test_clip_recovers_approximately_correct_offset(self) -> None:
        original = musical_signal(7.0)
        start_seconds = 2.0
        start = int(start_seconds * SAMPLE_RATE)
        clip = original[start : start + int(3.0 * SAMPLE_RATE)]
        match = match_landmarks(fingerprint_samples(clip), fingerprint_samples(original))
        expected_frame = int(start_seconds * SAMPLE_RATE / 512)
        self.assertLessEqual(abs(match.offset_frames - expected_frame), 3)
        self.assertGreater(match.votes, 0)

    def test_volume_change_preserves_fingerprint(self) -> None:
        signal = musical_signal()
        reference = fingerprint_samples(signal)
        quiet = fingerprint_samples(signal * 0.125)
        self.assertEqual(reference, quiet)

    def test_nonfinite_audio_is_rejected(self) -> None:
        signal = musical_signal()
        signal[100] = np.nan
        self.assertEqual(fingerprint_samples(signal), [])

    def test_unrelated_silence_gives_no_match(self) -> None:
        match = match_landmarks(fingerprint_samples(musical_signal()), [])
        self.assertEqual(match.votes, 0)


if __name__ == "__main__":
    unittest.main()
