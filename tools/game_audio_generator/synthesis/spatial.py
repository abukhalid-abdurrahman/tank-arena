"""Time-based processing: echo and reverberation."""
from __future__ import annotations

import numpy as np
from scipy import signal

from synthesis import filters


def echo(x: np.ndarray, sample_rate: int, time: float, feedback: float, mix: float, repeats: int = 5) -> np.ndarray:
    """Feedback delay with a finite number of repeats. The length does not change."""
    step = max(1, int(round(time * sample_rate)))
    out = x.copy()
    for index in range(1, repeats + 1):
        offset = step * index
        if offset >= len(x):
            break
        out[offset:] += x[:-offset] * (mix * feedback ** (index - 1))
    return out


def reverb(x: np.ndarray, sample_rate: int, decay: float, mix: float,
           rng: np.random.Generator, damping: float = 4000.0) -> np.ndarray:
    """Convolution with a synthetic impulse response (decaying filtered noise)."""
    n = max(8, int(decay * sample_rate))
    t = np.arange(n) / sample_rate
    impulse = filters.low_pass(rng.standard_normal(n), sample_rate, damping) * np.exp(-6.9 * t / decay)
    impulse[:int(0.008 * sample_rate)] = 0.0  # pre-delay keeps the attack clear
    impulse /= np.sqrt(np.sum(impulse ** 2)) + 1e-12
    if x.ndim == 1:
        wet = signal.fftconvolve(x, impulse)[:len(x)]
    else:
        wet = np.column_stack([signal.fftconvolve(c, impulse)[:len(x)] for c in x.T])
    return x + mix * wet
