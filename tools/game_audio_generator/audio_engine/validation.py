"""Checks that run before audio is exported."""
from __future__ import annotations

import numpy as np

from audio_engine.audio_buffer import AudioBuffer
from core.exceptions import AudioValidationError

SILENCE_THRESHOLD = 1e-4


def validate(buffer: AudioBuffer, allow_silence: bool = False) -> None:
    if buffer.frames == 0:
        raise AudioValidationError("Audio buffer is empty")
    if not np.all(np.isfinite(buffer.samples)):
        raise AudioValidationError("Audio contains NaN or infinity")
    if buffer.peak > 1.0:
        raise AudioValidationError(f"Audio would clip: peak {buffer.peak:.4f} > 1.0")
    if not allow_silence and buffer.peak < SILENCE_THRESHOLD:
        raise AudioValidationError("Audio is silent")


def loop_seam_ratio(buffer: AudioBuffer) -> float:
    """Jump from the last to the first frame, relative to typical large steps inside the file.

    A value near or below 1 means the seam is not different from normal audio.
    """
    if buffer.frames < 2:
        raise AudioValidationError("A loop needs at least two frames")
    steps = np.abs(np.diff(buffer.samples, axis=0))
    typical = np.maximum(np.percentile(steps, 99.5, axis=0), 1e-4)
    seam = np.abs(buffer.samples[0] - buffer.samples[-1])
    return float(np.max(seam / typical))
