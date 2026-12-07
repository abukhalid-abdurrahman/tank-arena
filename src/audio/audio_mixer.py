"""The single place that talks to pygame's mixer."""

from pathlib import Path
from typing import Callable, List, Optional, Protocol

import pygame

from resources.asset_catalog import MusicId, SoundId
from settings.audio_settings import AudioSettings

LOOP_FOREVER = -1
MILLISECONDS_PER_SECOND = 1000


class SoundSource(Protocol):
    """Hands out decoded sounds by id; the ResourceManager satisfies this."""

    def get_sound(self, sound_id: SoundId) -> pygame.mixer.Sound: ...


class ChannelLike(Protocol):
    def play(self, sound: pygame.mixer.Sound, loops: int = 0) -> None: ...
    def set_volume(self, volume: float) -> None: ...
    def pause(self) -> None: ...
    def unpause(self) -> None: ...
    def stop(self) -> None: ...


class MixerBackend(Protocol):
    """The parts of ``pygame.mixer`` the game uses; tests pass a fake."""

    music: "MusicBackend"

    def find_channel(self) -> Optional[ChannelLike]: ...
    def set_num_channels(self, count: int) -> None: ...
    def pause(self) -> None: ...  # every sound-effect channel; music is separate
    def unpause(self) -> None: ...


class MusicBackend(Protocol):
    def load(self, path: str) -> None: ...
    def play(self, loops: int = 0, start: float = 0.0, fade_ms: int = 0) -> None: ...
    def set_volume(self, volume: float) -> None: ...
    def fadeout(self, milliseconds: int) -> None: ...
    def stop(self) -> None: ...


class SoundLoop:
    """A continuously playing sound (e.g. an engine) that its owner controls independently.

    The owner sets a *relative* volume (0..1). The mixer multiplies it by
    the global effects volume, and re-applies it when that changes, so
    muting silences running engines and unmuting restores them exactly.
    """

    def __init__(self, channel: ChannelLike, volume: float, mixer: "AudioMixer") -> None:
        self._channel = channel
        self._volume = volume
        self._mixer = mixer
        self._paused = False  # paused by its owner, independent of a game-wide pause
        self.apply_gain()

    @property
    def volume(self) -> float:
        return self._volume

    def set_volume(self, volume: float) -> None:
        self._volume = volume
        self.apply_gain()

    def apply_gain(self) -> None:
        self._channel.set_volume(self._volume * self._mixer.effects_gain)

    @property
    def is_paused(self) -> bool:
        """Paused by its owner (not counting a game-wide ``AudioMixer.pause_effects``)."""
        return self._paused

    def pause(self) -> None:
        self._paused = True
        self._channel.pause()

    def resume(self) -> None:
        self._paused = False
        if not self._mixer.effects_paused:
            self._channel.unpause()

    def stop(self) -> None:
        self._channel.stop()
        self._mixer.forget_loop(self)


class AudioMixer:
    """Central playback control: sound effects, loops, music, volumes and mute.

    Responsibilities are split three ways in the game:

    * **ResourceManager** loads and caches sounds and music paths,
    * **AudioMixer** (this class) decides *how* they play: which mixer
      channel, at what volume, whether muted, which music track,
    * **components and listeners** decide *when* (a shot was fired, a
      shell hit, a tank is moving).

    Nothing else in the game imports ``pygame.mixer``. Gameplay code asks
    for ``play(SoundId.EXPLOSION)`` and never sees channels or files.

    Channels: a one-shot sound takes a free channel and is skipped if none
    is free, rather than cutting off another sound (like a running engine).
    ``AudioSettings.channels`` is sized so that does not happen in practice.

    Without an audio device (``enabled=False``) every call is a silent no-op,
    so the game and the tests run anywhere.
    """

    def __init__(
        self,
        settings: AudioSettings,
        sounds: SoundSource,
        music_path: Callable[[MusicId], Path],
        enabled: bool,
        backend: MixerBackend = pygame.mixer,  # type: ignore[assignment]  # the module satisfies the protocol
    ) -> None:
        self._sounds = sounds
        self._music_path = music_path
        self._enabled = enabled
        self._backend = backend
        self._fade_ms = round(settings.music_fade_duration * MILLISECONDS_PER_SECOND)
        self._effects_volume = settings.effects_volume
        self._music_volume = settings.music_volume
        self._muted = settings.muted
        self._effects_paused = False
        self._loops: List[SoundLoop] = []
        self._current_music: Optional[MusicId] = None
        if enabled:
            backend.set_num_channels(settings.channels)

    # --- Volume and mute -----------------------------------------------------

    @property
    def effects_volume(self) -> float:
        return self._effects_volume

    @property
    def music_volume(self) -> float:
        return self._music_volume

    @property
    def is_muted(self) -> bool:
        return self._muted

    @property
    def effects_gain(self) -> float:
        """The factor every sound effect is multiplied by right now."""
        return 0.0 if self._muted else self._effects_volume

    @property
    def music_gain(self) -> float:
        return 0.0 if self._muted else self._music_volume

    def set_effects_volume(self, volume: float) -> None:
        self._effects_volume = _clamp_volume(volume)
        self._apply_effects_gain()

    def set_music_volume(self, volume: float) -> None:
        self._music_volume = _clamp_volume(volume)
        self._apply_music_gain()

    def set_muted(self, muted: bool) -> None:
        # Mute is a separate flag, not "volume = 0": unmuting restores the
        # chosen volumes instead of having to remember them elsewhere.
        self._muted = muted
        self._apply_effects_gain()
        self._apply_music_gain()

    def toggle_mute(self) -> None:
        self.set_muted(not self._muted)

    # --- Game pause ----------------------------------------------------------

    @property
    def effects_paused(self) -> bool:
        return self._effects_paused

    def pause_effects(self) -> None:
        """Freeze every sound effect where it is (engines and one-shots alike); music keeps playing.

        The pause policy of the game: the world freezes, and so does
        everything it sounds like. An explosion does not finish booming over
        a frozen picture, and it continues exactly where it stopped on
        resume. The music is the menu-like background of the whole scene,
        so it keeps playing.
        """
        if self._effects_paused:
            return
        self._effects_paused = True
        if self._enabled:
            self._backend.pause()

    def resume_effects(self) -> None:
        """Undo ``pause_effects``; loops their owners paused themselves stay paused."""
        if not self._effects_paused:
            return
        self._effects_paused = False
        if not self._enabled:
            return
        self._backend.unpause()  # like pygame.mixer.unpause: every channel
        for loop in self._loops:
            if loop.is_paused:
                loop.pause()

    # --- Sound effects -------------------------------------------------------

    def play(self, sound_id: SoundId, volume: float = 1.0) -> None:
        """Play a one-shot sound effect at ``volume`` (relative to the effects volume)."""
        channel = self._free_channel()
        if channel is None:
            return
        channel.play(self._sounds.get_sound(sound_id))
        channel.set_volume(volume * self.effects_gain)

    def start_loop(self, sound_id: SoundId, volume: float) -> Optional[SoundLoop]:
        """Start a sound that repeats until stopped; None if no channel is available."""
        channel = self._free_channel()
        if channel is None:
            return None
        channel.play(self._sounds.get_sound(sound_id), loops=LOOP_FOREVER)
        loop = SoundLoop(channel, volume, self)
        self._loops.append(loop)
        return loop

    @property
    def active_loops(self) -> int:
        return len(self._loops)

    def forget_loop(self, loop: SoundLoop) -> None:
        if loop in self._loops:
            self._loops.remove(loop)

    # --- Music ---------------------------------------------------------------

    @property
    def current_music(self) -> Optional[MusicId]:
        return self._current_music

    def play_music(self, music_id: Optional[MusicId]) -> None:
        """Switch to ``music_id`` (None = silence). Asking for the current track changes nothing.

        Because of that rule, scenes can simply declare the music they want
        on every switch: going from the menu to the battle with the same
        track keeps it playing without a restart.
        """
        if music_id == self._current_music:
            return
        self._current_music = music_id
        if not self._enabled:
            return
        music = self._backend.music
        if music_id is None:
            music.fadeout(self._fade_ms)
            return
        music.load(str(self._music_path(music_id)))
        # pygame resets the music volume on load, so set it after loading.
        music.set_volume(self.music_gain)
        music.play(loops=LOOP_FOREVER, fade_ms=self._fade_ms)

    # --- Internals -----------------------------------------------------------

    def _free_channel(self) -> Optional[ChannelLike]:
        if not self._enabled:
            return None
        return self._backend.find_channel()

    def _apply_effects_gain(self) -> None:
        for loop in tuple(self._loops):
            loop.apply_gain()

    def _apply_music_gain(self) -> None:
        if self._enabled and self._current_music is not None:
            self._backend.music.set_volume(self.music_gain)


def _clamp_volume(volume: float) -> float:
    return min(max(volume, 0.0), 1.0)
