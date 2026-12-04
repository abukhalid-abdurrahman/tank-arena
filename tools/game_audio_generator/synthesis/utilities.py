"""Small helpers shared by the DSP modules and the sounds."""
from __future__ import annotations

import numpy as np


def time_axis(n: int, sample_rate: int) -> np.ndarray:
    return np.arange(n) / sample_rate


def db_to_gain(db: float) -> float:
    return float(10.0 ** (db / 20.0))


def peak(x: np.ndarray) -> float:
    return float(np.max(np.abs(x))) if x.size else 0.0


def unit_peak(x: np.ndarray) -> np.ndarray:
    """Scale to a peak of 1.0. Silence stays silence."""
    level = peak(x)
    return x / level if level > 1e-12 else x.copy()


def add_at(target: np.ndarray, source: np.ndarray, start: int, gain: float = 1.0) -> None:
    """Add ``source`` into ``target`` in place. The part after the end is cut off."""
    start = max(0, start)
    count = min(len(source), len(target) - start)
    if count > 0:
        target[start:start + count] += source[:count] * gain


def add_wrapped(target: np.ndarray, source: np.ndarray, start: int, gain: float = 1.0) -> None:
    """Add ``source`` into a loop buffer. The part after the end continues at the start."""
    indices = (start + np.arange(len(source))) % len(target)
    np.add.at(target, indices, source * gain)


def pan(mono: np.ndarray, position: float) -> np.ndarray:
    """Constant-power panning. ``position`` is -1 (left) to 1 (right)."""
    angle = (np.clip(position, -1.0, 1.0) + 1.0) * np.pi / 4.0
    return np.column_stack((mono * np.cos(angle), mono * np.sin(angle)))


def loop_frequency(frequency: float, n: int, sample_rate: int) -> float:
    """Return the nearest frequency that has a whole number of cycles in ``n`` samples."""
    cycles = max(1, round(frequency * n / sample_rate))
    return cycles * sample_rate / n
