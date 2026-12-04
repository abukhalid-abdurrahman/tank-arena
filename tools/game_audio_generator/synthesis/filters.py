"""Butterworth filters, in a causal form and in a circular (loop-safe) form."""
from __future__ import annotations

import numpy as np
from scipy import signal


def _limit(cutoff: float, sample_rate: int) -> float:
    return float(np.clip(cutoff, 5.0, sample_rate * 0.49))


def _apply(x: np.ndarray, sample_rate: int, cutoff: float | list[float], kind: str, order: int) -> np.ndarray:
    sos = signal.butter(order, cutoff, btype=kind, fs=sample_rate, output="sos")
    return signal.sosfilt(sos, x, axis=0)


def low_pass(x: np.ndarray, sample_rate: int, cutoff: float, order: int = 2) -> np.ndarray:
    return _apply(x, sample_rate, _limit(cutoff, sample_rate), "lowpass", order)


def high_pass(x: np.ndarray, sample_rate: int, cutoff: float, order: int = 2) -> np.ndarray:
    return _apply(x, sample_rate, _limit(cutoff, sample_rate), "highpass", order)


def band_pass(x: np.ndarray, sample_rate: int, low: float, high: float, order: int = 2) -> np.ndarray:
    return _apply(x, sample_rate, [_limit(low, sample_rate), _limit(high, sample_rate)], "bandpass", order)


def circular_band(x: np.ndarray, sample_rate: int, low: float | None = None,
                  high: float | None = None, order: int = 2) -> np.ndarray:
    """Filter a loop in the frequency domain. The output stays periodic.

    It uses the Butterworth magnitude response with zero phase.
    """
    frequencies = np.fft.rfftfreq(len(x), 1 / sample_rate)
    response = np.ones_like(frequencies)
    if low is not None:
        ratio = (frequencies / low) ** (2 * order)
        response *= np.sqrt(ratio / (1 + ratio))
    if high is not None:
        response /= np.sqrt(1 + (frequencies / high) ** (2 * order))
    if x.ndim == 2:
        response = response[:, None]
    return np.fft.irfft(np.fft.rfft(x, axis=0) * response, len(x), axis=0)


def closing_low_pass(x: np.ndarray, sample_rate: int, start: float, end: float, time_constant: float) -> np.ndarray:
    """Low-pass whose brightness falls from ``start`` to ``end`` Hz (cross-fade of two filters)."""
    mix = np.exp(-np.arange(len(x)) / sample_rate / time_constant)
    return low_pass(x, sample_rate, start) * mix + low_pass(x, sample_rate, end) * (1 - mix)
