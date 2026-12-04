"""Noise generators. All randomness comes from the given NumPy generator."""
from __future__ import annotations

import numpy as np

from synthesis import filters
from synthesis.utilities import unit_peak


def white(n: int, rng: np.random.Generator) -> np.ndarray:
    return rng.uniform(-1.0, 1.0, n)


def pink(n: int, rng: np.random.Generator) -> np.ndarray:
    """Noise with a 1/f power spectrum. The result is periodic, so it can loop."""
    spectrum = np.fft.rfft(rng.standard_normal(n))
    scale = np.ones(len(spectrum))
    scale[1:] = 1 / np.sqrt(np.arange(1, len(spectrum)))
    scale[0] = 0.0
    return unit_peak(np.fft.irfft(spectrum * scale, n))


def band(n: int, sample_rate: int, rng: np.random.Generator,
         low: float | None = None, high: float | None = None, order: int = 2) -> np.ndarray:
    """White noise limited to a frequency band, scaled to a peak of 1."""
    x = white(n, rng)
    if low is not None:
        x = filters.high_pass(x, sample_rate, low, order)
    if high is not None:
        x = filters.low_pass(x, sample_rate, high, order)
    return unit_peak(x)


def periodic_band(n: int, sample_rate: int, rng: np.random.Generator,
                  low: float | None = None, high: float | None = None, order: int = 2) -> np.ndarray:
    """Band-limited noise that loops without a seam."""
    return unit_peak(filters.circular_band(white(n, rng), sample_rate, low, high, order))


def slow_random(n: int, sample_rate: int, rng: np.random.Generator, rate: float) -> np.ndarray:
    """Smooth, loopable random curve in [-1, 1] with changes up to about ``rate`` Hz."""
    spectrum = np.zeros(n // 2 + 1, dtype=complex)
    bins = max(2, min(len(spectrum), int(rate * n / sample_rate) + 1))
    spectrum[1:bins] = rng.standard_normal(bins - 1) + 1j * rng.standard_normal(bins - 1)
    return unit_peak(np.fft.irfft(spectrum, n))
