"""Gives a GameObject the ability to play sound effects."""

from typing import Protocol

import pygame

from components.component import Component
from resources.asset_catalog import SoundId


class SoundSource(Protocol):
    """Anything that hands out decoded sounds by id; ResourceManager satisfies this."""

    def get_sound(self, sound_id: SoundId) -> pygame.mixer.Sound: ...


class AudioComponent(Component):
    """Plays catalog sounds on behalf of its owner.

    Sounds come from the shared, cached ResourceManager (through the small
    ``SoundSource`` protocol), so components never load audio files
    themselves, and tests can pass a fake source.

    This step only lays the foundation. Which sound plays when (engine,
    shot, explosion) belongs to the gameplay components that come later.
    """

    def __init__(self, sound_source: SoundSource) -> None:
        super().__init__()
        self._sound_source = sound_source

    def play(self, sound_id: SoundId) -> None:
        """Play ``sound_id`` once; do nothing when the game runs without an audio device."""
        if pygame.mixer.get_init() is None:
            return
        self._sound_source.get_sound(sound_id).play()
