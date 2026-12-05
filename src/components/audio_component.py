"""Gives a GameObject sound effects and looping sounds tied to its lifetime."""

from typing import Dict, Tuple

from audio.audio_mixer import AudioMixer, SoundLoop
from components.component import Component
from resources.asset_catalog import SoundId


class AudioComponent(Component):
    """Plays sounds on behalf of its owner through the shared AudioMixer.

    One-shot sounds (``play``) fire and forget. Loops (``start_loop``) are
    owned by this component: it can change their volume, it pauses them
    when the object is deactivated, and it always stops them when the
    object is destroyed. A destroyed tank can't leave its engine running.

    Each tank has its own AudioComponent, so two engines are independent
    loops on independent channels.

    How sounds reach the speakers (channels, global volume, mute) is the
    AudioMixer's job; this component only knows sound ids.
    """

    def __init__(self, mixer: AudioMixer) -> None:
        super().__init__()
        self._mixer = mixer
        self._loops: Dict[SoundId, SoundLoop] = {}

    def play(self, sound_id: SoundId) -> None:
        """Play ``sound_id`` once."""
        self._mixer.play(sound_id)

    def start_loop(self, sound_id: SoundId, volume: float) -> None:
        """Start ``sound_id`` looping (no-op if it already loops or no channel is free)."""
        if sound_id in self._loops:
            return
        loop = self._mixer.start_loop(sound_id, volume)
        if loop is not None:
            self._loops[sound_id] = loop

    def set_loop_volume(self, sound_id: SoundId, volume: float) -> None:
        loop = self._loops.get(sound_id)
        if loop is not None:
            loop.set_volume(volume)

    def stop_loop(self, sound_id: SoundId) -> None:
        loop = self._loops.pop(sound_id, None)
        if loop is not None:
            loop.stop()

    @property
    def looping_sounds(self) -> Tuple[SoundId, ...]:
        return tuple(self._loops)

    def on_active_changed(self, active: bool) -> None:
        for loop in self._loops.values():
            if active:
                loop.resume()
            else:
                loop.pause()

    def on_destroy(self) -> None:
        for sound_id in tuple(self._loops):
            self.stop_loop(sound_id)
