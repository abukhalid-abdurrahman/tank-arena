"""Frequency, amplitude and pitch modulation."""
from __future__ import annotations

import numpy as np

from synthesis import oscillators


def vibrato(frequency: float, n: int, sample_rate: int, rate: float, depth: float,
            delay: float = 0.0) -> np.ndarray:
    """Pitch modulation: a frequency curve that moves by +/- ``depth`` (a ratio)."""
    t = np.arange(n) / sample_rate
    onset = np.clip((t - delay) / 0.1, 0.0, 1.0) if delay else 1.0
    return frequency * (1 + depth * onset * np.sin(2 * np.pi * rate * t))


def pitch_modulate(frequency: float, curve: np.ndarray, semitones: float) -> np.ndarray:
    """Move a pitch by ``curve`` (values in [-1, 1]) times ``semitones``."""
    return frequency * 2 ** (curve * semitones / 12)


def amplitude_modulate(x: np.ndarray, modulator: np.ndarray, depth: float) -> np.ndarray:
    """Scale gain between 1 - depth and 1 following a modulator in [-1, 1]."""
    return x * (1 - depth * 0.5 * (1 - modulator))


def fm(carrier: float | np.ndarray, ratio: float, index: float | np.ndarray,
       n: int, sample_rate: int) -> np.ndarray:
    """Two-operator frequency modulation (phase modulation form)."""
    carrier_curve = np.broadcast_to(np.asarray(carrier, dtype=float), (n,))
    phase = 2 * np.pi * np.cumsum(carrier_curve) / sample_rate
    modulator = oscillators.sine(carrier_curve * ratio, n, sample_rate)
    return np.sin(phase + index * modulator)
