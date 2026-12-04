from __future__ import annotations

from dataclasses import dataclass

from core.exceptions import ConfigurationError


@dataclass(frozen=True)
class AudioConfig:
    """Global output settings."""

    sample_rate: int = 44_100
    channels: int | None = None
    """1 = mono, 2 = stereo, None = keep the native layout of each sound."""
    bit_depth: int = 16
    volume: float = 1.0
    edge_fade_in: float = 0.001
    edge_fade_out: float = 0.008

    def __post_init__(self) -> None:
        if not 8_000 <= self.sample_rate <= 192_000:
            raise ConfigurationError(f"sample_rate must be 8000..192000, got {self.sample_rate}")
        if self.channels not in (None, 1, 2):
            raise ConfigurationError(f"channels must be 1, 2 or None, got {self.channels}")
        if self.bit_depth not in (8, 16):
            raise ConfigurationError(f"bit_depth must be 8 or 16, got {self.bit_depth}")
        if not 0.0 <= self.volume <= 1.0:
            raise ConfigurationError(f"volume must be 0..1, got {self.volume}")
        if self.edge_fade_in < 0 or self.edge_fade_out < 0:
            raise ConfigurationError("fade times cannot be negative")
