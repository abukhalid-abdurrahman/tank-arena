"""Registry of sound generators with automatic package discovery."""
from __future__ import annotations

import importlib
import inspect
import pkgutil
from collections.abc import Iterator

from core.exceptions import RegistrationError, UnknownSoundError
from core.sound_generator import SoundGenerator


class SoundRegistry:
    def __init__(self) -> None:
        self._generators: dict[str, SoundGenerator] = {}

    def register(self, generator: SoundGenerator) -> None:
        if not isinstance(generator, SoundGenerator):
            raise RegistrationError(f"{generator!r} is not a SoundGenerator")
        sound_id = getattr(generator, "sound_id", "")
        if not sound_id:
            raise RegistrationError(f"{type(generator).__name__} has no sound_id")
        if sound_id in self._generators:
            raise RegistrationError(f"Sound '{sound_id}' is already registered")
        self._generators[sound_id] = generator

    def discover(self, package_name: str) -> None:
        """Import all modules below a package and register each concrete generator."""
        package = importlib.import_module(package_name)
        for info in pkgutil.walk_packages(package.__path__, f"{package_name}."):
            module = importlib.import_module(info.name)
            for _, member in inspect.getmembers(module, inspect.isclass):
                if (issubclass(member, SoundGenerator) and member.__module__ == module.__name__
                        and not inspect.isabstract(member)):
                    self.register(member())

    def get(self, sound_id: str) -> SoundGenerator:
        try:
            return self._generators[sound_id]
        except KeyError:
            raise UnknownSoundError(
                f"Unknown sound '{sound_id}'. Available: {', '.join(self.ids())}") from None

    def ids(self) -> list[str]:
        return sorted(self._generators)

    def __iter__(self) -> Iterator[SoundGenerator]:
        return (self._generators[key] for key in self.ids())

    def __len__(self) -> int:
        return len(self._generators)
