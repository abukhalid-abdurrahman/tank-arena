"""Gives a GameObject the ability to play sound effects and looping sounds."""

from typing import Dict, Optional, Protocol

import pygame

from components.component import Component
from resources.asset_catalog import SoundId

LOOP_FOREVER = -1


class SoundSource(Protocol):
    """Anything that hands out decoded sounds by id; ResourceManager satisfies this."""

    def get_sound(self, sound_id: SoundId) -> pygame.mixer.Sound: ...


class AudioComponent(Component):
    """Plays catalog sounds on behalf of its owner.

    Sounds come from the shared, cached ResourceManager (through the small
    ``SoundSource`` protocol), so components never load audio files
    themselves, and tests can pass a fake source.

    One-shot sounds (``play``) fire and forget. Loops (``start_loop``) are
    owned by this component: it remembers their mixer channels, so loops
    can be faded with ``set_loop_volume``, are paused when the object is
    deactivated, and are always stopped when the object is destroyed. A
    destroyed tank can't leave its engine running.

    Without an audio device every call is a silent no-op.
    """

    def __init__(self, sound_source: SoundSource) -> None:
        super().__init__()
        self._sound_source = sound_source
        self._loops: Dict[SoundId, pygame.mixer.Channel] = {}

    def play(self, sound_id: SoundId) -> None:
        """Play ``sound_id`` once."""
        if _audio_available():
            self._sound_source.get_sound(sound_id).play()

    def start_loop(self, sound_id: SoundId, volume: float) -> None:
        """Start ``sound_id`` looping on its own channel (no-op if already looping)."""
        if not _audio_available() or sound_id in self._loops:
            return
        channel: Optional[pygame.mixer.Channel] = self._sound_source.get_sound(sound_id).play(loops=LOOP_FOREVER)
        if channel is None:
            return  # all mixer channels busy: skip rather than steal one from another sound
        channel.set_volume(volume)
        self._loops[sound_id] = channel

    def set_loop_volume(self, sound_id: SoundId, volume: float) -> None:
        channel = self._loops.get(sound_id)
        if channel is not None:
            channel.set_volume(volume)

    def stop_loop(self, sound_id: SoundId) -> None:
        channel = self._loops.pop(sound_id, None)
        if channel is not None:
            channel.stop()

    @property
    def looping_sounds(self) -> tuple:
        return tuple(self._loops)

    def on_active_changed(self, active: bool) -> None:
        for channel in self._loops.values():
            if active:
                channel.unpause()
            else:
                channel.pause()

    def on_destroy(self) -> None:
        for sound_id in tuple(self._loops):
            self.stop_loop(sound_id)


def _audio_available() -> bool:
    return pygame.mixer.get_init() is not None
