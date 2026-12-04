"""Turn a generator request into a finished, validated buffer."""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from types import MappingProxyType
from typing import Any

import numpy as np

from audio_engine.audio_buffer import AudioBuffer
from audio_engine.audio_config import AudioConfig
from audio_engine.validation import validate
from core.exceptions import AudioValidationError
from core.generation_context import GenerationContext
from core.sound_generator import SoundGenerator
from effects.base import Effect, apply_chain, apply_chain_periodic
from synthesis import dynamics, envelopes, filters


class Renderer:
    def __init__(self, config: AudioConfig, master_effects: Sequence[Effect] = ()) -> None:
        self.config = config
        self.master_effects = tuple(master_effects)

    def render(self, generator: SoundGenerator, parameters: Mapping[str, Any], seed: int) -> AudioBuffer:
        rate = self.config.sample_rate
        context = GenerationContext(rate, seed, MappingProxyType(generator.resolve(parameters)))
        raw = AudioBuffer(generator.generate(context), rate)
        validate_finite_input(raw)
        data = raw.samples
        # Global processing: sub-sonic cleanup, master chain, level, fades.
        if generator.loopable:
            data = filters.circular_band(data, rate, low=22.0)
            data = apply_chain_periodic(data, rate, self.master_effects)
        else:
            data = filters.high_pass(data, rate, 22.0)
            data = apply_chain(data, rate, self.master_effects)
            data = envelopes.fade(data, rate, self.config.edge_fade_in, self.config.edge_fade_out)
        data = dynamics.remove_dc(data) if generator.loopable else data
        data = dynamics.normalize(data, generator.level_db) * self.config.volume
        result = AudioBuffer(data, rate)
        if self.config.channels is not None:
            result = result.with_channels(self.config.channels)
        validate(result, allow_silence=self.config.volume == 0)
        return result


def validate_finite_input(buffer: AudioBuffer) -> None:
    """Reject broken generator output before filters spread the damage."""
    if buffer.frames == 0:
        raise AudioValidationError("Generator returned an empty buffer")
    if not np.all(np.isfinite(buffer.samples)):
        raise AudioValidationError("Generator returned NaN or infinity")
