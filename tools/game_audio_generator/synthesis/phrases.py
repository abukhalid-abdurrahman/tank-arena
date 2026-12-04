"""Render short note sequences."""
from __future__ import annotations

from collections.abc import Sequence

import numpy as np

from synthesis.instruments import Instrument
from synthesis.theory import midi_to_frequency
from synthesis.utilities import add_at

Note = tuple[float, float, int, float]
"""(start in seconds, length in seconds, MIDI note, velocity)."""


def render_phrase(notes: Sequence[Note], instrument: Instrument, n: int, sample_rate: int,
                  pitch: float = 1.0, time_scale: float = 1.0) -> np.ndarray:
    out = np.zeros(n)
    for start, length, note, velocity in notes:
        tone = instrument.play(midi_to_frequency(note) * pitch, length * time_scale, sample_rate)
        add_at(out, tone, int(round(start * time_scale * sample_rate)), velocity)
    return out
