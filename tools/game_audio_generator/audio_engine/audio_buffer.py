from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from core.exceptions import AudioValidationError


@dataclass(frozen=True)
class AudioBuffer:
    """Float audio with shape (frames, channels)."""

    samples: np.ndarray
    sample_rate: int

    def __post_init__(self) -> None:
        data = np.asarray(self.samples, dtype=np.float64)
        if data.ndim == 1:
            data = data[:, None]
        if data.ndim != 2 or data.shape[1] not in (1, 2):
            raise AudioValidationError(f"Expected (frames,) or (frames, 1|2), got {data.shape}")
        if self.sample_rate <= 0:
            raise AudioValidationError("sample_rate must be positive")
        object.__setattr__(self, "samples", data)

    @property
    def frames(self) -> int:
        return len(self.samples)

    @property
    def channels(self) -> int:
        return self.samples.shape[1]

    @property
    def duration(self) -> float:
        return self.frames / self.sample_rate

    @property
    def peak(self) -> float:
        return float(np.max(np.abs(self.samples))) if self.frames else 0.0

    def with_channels(self, channels: int) -> AudioBuffer:
        if channels == self.channels:
            return self
        if channels == 2:
            return AudioBuffer(np.repeat(self.samples, 2, axis=1), self.sample_rate)
        return AudioBuffer(self.samples.mean(axis=1), self.sample_rate)
