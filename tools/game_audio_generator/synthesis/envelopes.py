"""Amplitude envelopes and fades."""
from __future__ import annotations

from collections.abc import Sequence

import numpy as np


def custom(points: Sequence[tuple[float, float]], n: int, sample_rate: int) -> np.ndarray:
    """Piecewise linear envelope from (time in seconds, level) points."""
    times, levels = zip(*points)
    if np.any(np.diff(times) < -1e-9):
        raise ValueError(f"Envelope times must not decrease: {times}")
    return np.interp(np.arange(n) / sample_rate, times, levels)


def adsr(n: int, sample_rate: int, attack: float, decay: float, sustain: float, release: float) -> np.ndarray:
    """ADSR envelope that fits into ``n`` samples. The release ends at zero."""
    total = n / sample_rate
    scale = min(1.0, total / max(attack + decay + release, 1e-9))
    a, d, r = attack * scale, decay * scale, release * scale
    release_start = max(a + d, total - r)
    env = custom([(0, 0), (a, 1), (a + d, sustain), (release_start, sustain), (total, 0)], n, sample_rate)
    env[-1] = 0.0
    return env


def attack_decay(n: int, sample_rate: int, attack: float, decay: float) -> np.ndarray:
    """Linear attack followed by exponential decay with time constant ``decay``."""
    t = np.arange(n) / sample_rate
    rise = np.clip(t / max(attack, 1 / sample_rate), 0.0, 1.0)
    return rise * np.exp(-np.maximum(t - attack, 0.0) / decay)


def exponential_decay(n: int, sample_rate: int, decay: float) -> np.ndarray:
    return np.exp(-np.arange(n) / sample_rate / decay)


def fade(x: np.ndarray, sample_rate: int, fade_in: float = 0.0, fade_out: float = 0.0) -> np.ndarray:
    """Raised-cosine fades. Works for mono and stereo."""
    gain = np.ones(len(x))
    for seconds, is_start in ((fade_in, True), (fade_out, False)):
        count = min(len(x), int(round(seconds * sample_rate)))
        if count > 1:
            ramp = 0.5 - 0.5 * np.cos(np.linspace(0, np.pi, count))
            if is_start:
                gain[:count] *= ramp
            else:
                gain[-count:] *= ramp[::-1]
    return x * (gain if x.ndim == 1 else gain[:, None])
