"""The common interface of all sounds."""
from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Mapping
from typing import Any, ClassVar

import numpy as np

from core.generation_context import GenerationContext
from core.parameters import Parameter, Value, resolve_parameters


def standard_parameters(duration: float, minimum: float = 0.05, maximum: float = 10.0) -> tuple[Parameter, ...]:
    """Parameters that every sound effect supports."""
    return (
        Parameter("duration", float(duration), minimum, maximum, help="length in seconds"),
        Parameter("intensity", 0.8, 0.0, 1.0, help="aggressiveness (drive, brightness, debris)"),
        Parameter("pitch", 1.0, 0.25, 4.0, help="frequency multiplier"),
    )


class SoundGenerator(ABC):
    """Base class of every sound.

    A subclass declares metadata as class attributes and implements ``generate``.
    It must be stateless and must create randomness only through ``context.rng``.
    """

    sound_id: ClassVar[str]
    description: ClassVar[str]
    category: ClassVar[str]
    loopable: ClassVar[bool] = False
    level_db: ClassVar[float] = -1.0
    """Peak level after normalization. It sets the loudness balance between sounds."""
    PARAMETERS: ClassVar[tuple[Parameter, ...]] = ()

    def resolve(self, overrides: Mapping[str, Any]) -> dict[str, Value]:
        """Validate overrides. Override this method to add cross-parameter rules."""
        return resolve_parameters(self.PARAMETERS, overrides)

    @abstractmethod
    def generate(self, context: GenerationContext) -> np.ndarray:
        """Return float samples with shape (frames,) for mono or (frames, 2) for stereo.

        The level is free: the renderer normalizes the result.
        """
