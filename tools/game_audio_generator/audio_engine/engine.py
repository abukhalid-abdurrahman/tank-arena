"""The public facade of the tool."""
from __future__ import annotations

import os
import secrets
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from audio_engine.audio_buffer import AudioBuffer
from audio_engine.audio_config import AudioConfig
from audio_engine.exporter import WavExporter
from audio_engine.mixer import Layer, Mixer
from audio_engine.renderer import Renderer
from core.exceptions import ParameterError
from core.sound_generator import SoundGenerator
from core.sound_registry import SoundRegistry
from effects.base import Effect
from presets.default_presets import preset_parameters

DEFAULT_SEED = 1234


@dataclass(frozen=True)
class GenerationResult:
    sound: str
    seed: int
    buffer: AudioBuffer
    path: Path | None = None


class AudioEngine:
    def __init__(self, config: AudioConfig | None = None, registry: SoundRegistry | None = None,
                 master_effects: Sequence[Effect] = ()) -> None:
        """Without a registry, all generators in the ``sounds`` package are discovered."""
        self.config = config or AudioConfig()
        if registry is None:
            registry = SoundRegistry()
            registry.discover("sounds")
        self.registry = registry
        self.renderer = Renderer(self.config, master_effects)
        self.mixer = Mixer()
        self.exporter = WavExporter(self.config.bit_depth)

    def register(self, generator: SoundGenerator) -> None:
        self.registry.register(generator)

    def available_sounds(self) -> list[str]:
        return self.registry.ids()

    def render(self, sound: str, parameters: Mapping[str, Any] | None = None,
               seed: int | None = None, preset: str = "default") -> GenerationResult:
        """Generate in memory. Without a seed, a random one is chosen and reported."""
        generator = self.registry.get(sound)
        if seed is None:
            seed = secrets.randbelow(2 ** 31)
        if not isinstance(seed, int) or seed < 0:
            raise ParameterError(f"seed must be a non-negative integer, got {seed!r}")
        merged = {**preset_parameters(sound, preset), **(parameters or {})}
        return GenerationResult(sound, seed, self.renderer.render(generator, merged, seed))

    def generate(self, sound: str, output: str | os.PathLike[str],
                 parameters: Mapping[str, Any] | None = None, seed: int | None = None,
                 preset: str = "default") -> GenerationResult:
        result = self.render(sound, parameters, seed, preset)
        path = self.exporter.export(result.buffer, output)
        return GenerationResult(result.sound, result.seed, result.buffer, path)

    def generate_all(self, output_dir: str | os.PathLike[str] = "output",
                     seed: int = DEFAULT_SEED) -> list[GenerationResult]:
        """Export every registered sound with its default preset."""
        directory = Path(output_dir)
        return [self.generate(name, directory / f"{name}.wav", seed=seed) for name in self.available_sounds()]

    def mix(self, layers: Sequence[Layer], output: str | os.PathLike[str] | None = None) -> AudioBuffer:
        """Combine rendered buffers, optionally exporting the mix."""
        result = self.mixer.mix(layers)
        if output is not None:
            self.exporter.export(result, output)
        return result
