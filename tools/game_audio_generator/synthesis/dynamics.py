"""Gain, saturation, compression and level control."""
from __future__ import annotations

import numpy as np
from scipy import ndimage, signal

from synthesis.utilities import db_to_gain, peak


def gain(x: np.ndarray, db: float) -> np.ndarray:
    return x * db_to_gain(db)


def saturate(x: np.ndarray, drive: float) -> np.ndarray:
    """tanh soft clipping. Full scale input stays at full scale."""
    if drive <= 0:
        return x.copy()
    return np.tanh(drive * x) / np.tanh(drive)


def compress(x: np.ndarray, sample_rate: int, threshold_db: float = -18.0, ratio: float = 3.0,
             attack: float = 0.005, release: float = 0.08, makeup_db: float = 0.0) -> np.ndarray:
    """Feed-forward compressor with linked channels and a short look-ahead."""
    level = np.abs(x) if x.ndim == 1 else np.max(np.abs(x), axis=1)
    held = ndimage.maximum_filter1d(level, size=max(1, int(2 * attack * sample_rate)))
    coefficient = np.exp(-1 / (release * sample_rate))
    smooth = signal.lfilter([1 - coefficient], [1, -coefficient], held)
    over = np.maximum(20 * np.log10(np.maximum(smooth, 1e-9)) - threshold_db, 0.0)
    curve = 10 ** ((makeup_db - over * (1 - 1 / ratio)) / 20)
    return x * (curve if x.ndim == 1 else curve[:, None])


def normalize(x: np.ndarray, peak_db: float) -> np.ndarray:
    """Scale so that the highest sample is at ``peak_db`` dBFS. Silence is unchanged."""
    level = peak(x)
    return x * (db_to_gain(peak_db) / level) if level > 1e-9 else np.zeros_like(x)


def remove_dc(x: np.ndarray) -> np.ndarray:
    return x - np.mean(x, axis=0) if len(x) else x.copy()
