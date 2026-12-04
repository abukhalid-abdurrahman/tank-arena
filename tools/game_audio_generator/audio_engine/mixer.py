"""Combine finished buffers into one."""
from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np

from audio_engine.audio_buffer import AudioBuffer
from core.exceptions import AudioValidationError
from synthesis.utilities import add_at, db_to_gain, pan, peak


@dataclass(frozen=True)
class Layer:
    buffer: AudioBuffer
    gain_db: float = 0.0
    offset: float = 0.0
    """Start time in seconds."""
    pan: float | None = None
    """-1..1. Used only for mono buffers in a stereo mix."""


class Mixer:
    def mix(self, layers: Sequence[Layer], ceiling_db: float = -1.0) -> AudioBuffer:
        """Sum the layers. The result is turned down only if it is above the ceiling."""
        if not layers:
            raise AudioValidationError("Nothing to mix")
        rate = layers[0].buffer.sample_rate
        if any(layer.buffer.sample_rate != rate for layer in layers):
            raise AudioValidationError("All layers need the same sample rate")
        if any(layer.offset < 0 for layer in layers):
            raise AudioValidationError("Layer offset cannot be negative")
        stereo = any(layer.buffer.channels == 2 or layer.pan is not None for layer in layers)
        channels = 2 if stereo else 1
        frames = max(int(round(l.offset * rate)) + l.buffer.frames for l in layers)
        out = np.zeros((frames, channels))
        for layer in layers:
            data = layer.buffer.samples
            if stereo and layer.buffer.channels == 1:
                data = pan(data[:, 0], layer.pan) if layer.pan is not None else np.repeat(data, 2, axis=1)
            add_at(out, data, int(round(layer.offset * rate)), db_to_gain(layer.gain_db))
        ceiling = db_to_gain(ceiling_db)
        if peak(out) > ceiling:
            out *= ceiling / peak(out)
        return AudioBuffer(out, rate)
