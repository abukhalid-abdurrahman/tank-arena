"""Toggles mute when the configured key is pressed."""

import pygame

from audio.audio_mixer import AudioMixer


class MuteHotkey:
    """Application-level shortcut, like closing the window: it works in every scene.

    It is not a player action, so it does not go through the per-player
    InputSystem. The game loop hands it events the same way it hands them
    to the InputSystem and the SceneManager.
    """

    def __init__(self, mixer: AudioMixer, key_code: int) -> None:
        self._mixer = mixer
        self._key_code = key_code

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN and event.key == self._key_code:
            self._mixer.toggle_mute()
