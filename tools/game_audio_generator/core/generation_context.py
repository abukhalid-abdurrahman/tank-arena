"""Everything a sound generator is allowed to know about the current request."""
from __future__ import annotations

import zlib
from collections.abc import Mapping
from dataclasses import dataclass, field
from types import MappingProxyType

import numpy as np

from core.parameters import Value


@dataclass(frozen=True)
class GenerationContext:
    """Immutable input of one generation request."""

    sample_rate: int
    seed: int
    parameters: Mapping[str, Value] = field(default_factory=lambda: MappingProxyType({}))

    def rng(self, label: str) -> np.random.Generator:
        """Return an independent random stream for one layer.

        The stream depends only on (seed, label). So adding a new layer does not
        change the random values of the existing layers.
        """
        return np.random.default_rng([self.seed, zlib.crc32(label.encode("utf-8"))])

    def samples(self, seconds: float) -> int:
        return max(1, int(round(seconds * self.sample_rate)))

    def number(self, name: str) -> float:
        return float(self.parameters[name])

    def text(self, name: str) -> str:
        return str(self.parameters[name])

    @property
    def length(self) -> int:
        """Total sample count that follows from the ``duration`` parameter."""
        return self.samples(self.number("duration"))
