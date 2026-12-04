"""Oscillators. Frequency may be a number or a per-sample array."""
from __future__ import annotations

import numpy as np

Frequency = float | np.ndarray


def _phase(frequency: Frequency, n: int, sample_rate: int, phase: float) -> tuple[np.ndarray, np.ndarray]:
    """Return (phase in cycles [0, 1), phase step per sample)."""
    step = np.broadcast_to(np.asarray(frequency, dtype=float), (n,)) / sample_rate
    accumulated = np.concatenate(([0.0], np.cumsum(step[:-1]))) + phase
    return accumulated % 1.0, step


def _poly_blep(t: np.ndarray, dt: np.ndarray) -> np.ndarray:
    """Correction around a waveform step. It strongly reduces aliasing."""
    dt = np.clip(np.abs(dt), 1e-9, 0.5)
    out = np.zeros_like(t)
    low = t < dt
    x = t[low] / dt[low]
    out[low] = 2 * x - x * x - 1
    high = t > 1 - dt
    x = (t[high] - 1) / dt[high]
    out[high] = x * x + 2 * x + 1
    return out


def sine(frequency: Frequency, n: int, sample_rate: int, phase: float = 0.0) -> np.ndarray:
    t, _ = _phase(frequency, n, sample_rate, phase)
    return np.sin(2 * np.pi * t)


def square(frequency: Frequency, n: int, sample_rate: int, phase: float = 0.0, duty: float = 0.5) -> np.ndarray:
    t, dt = _phase(frequency, n, sample_rate, phase)
    wave = np.where(t < duty, 1.0, -1.0)
    return wave + _poly_blep(t, dt) - _poly_blep((t - duty) % 1.0, dt)


def sawtooth(frequency: Frequency, n: int, sample_rate: int, phase: float = 0.0) -> np.ndarray:
    t, dt = _phase(frequency, n, sample_rate, phase)
    return 2 * t - 1 - _poly_blep(t, dt)


def triangle(frequency: Frequency, n: int, sample_rate: int, phase: float = 0.0) -> np.ndarray:
    t, _ = _phase(frequency, n, sample_rate, phase)
    return 1 - 4 * np.abs(t - 0.5)


def sweep(start: float, end: float, n: int, curve: float = 1.0) -> np.ndarray:
    """Exponential frequency sweep, used as the ``frequency`` of any oscillator.

    ``curve`` > 1 moves most of the change to the beginning.
    """
    progress = 1 - (1 - np.linspace(0.0, 1.0, n)) ** curve
    return start * (end / start) ** progress


def modal(frequencies: list[float], decays: list[float], amplitudes: list[float],
          n: int, sample_rate: int, rng: np.random.Generator) -> np.ndarray:
    """Sum of decaying sine partials. It models struck metal."""
    t = np.arange(n) / sample_rate
    out = np.zeros(n)
    for frequency, decay, amplitude in zip(frequencies, decays, amplitudes, strict=True):
        if frequency < sample_rate / 2:
            out += amplitude * np.exp(-t / decay) * np.sin(2 * np.pi * frequency * t + rng.uniform(0, 0.4))
    return out
