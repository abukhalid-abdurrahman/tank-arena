import pygame

from audio.mute_hotkey import MuteHotkey
from audio_fakes import make_mixer

MUTE_KEY = 42
OTHER_KEY = 7


def test_mute_key_toggles_mute():
    mixer, _ = make_mixer()
    hotkey = MuteHotkey(mixer, MUTE_KEY)

    hotkey.handle_event(pygame.event.Event(pygame.KEYDOWN, key=MUTE_KEY))
    assert mixer.is_muted

    hotkey.handle_event(pygame.event.Event(pygame.KEYDOWN, key=MUTE_KEY))
    assert not mixer.is_muted


def test_other_keys_and_key_releases_are_ignored():
    mixer, _ = make_mixer()
    hotkey = MuteHotkey(mixer, MUTE_KEY)

    hotkey.handle_event(pygame.event.Event(pygame.KEYDOWN, key=OTHER_KEY))
    hotkey.handle_event(pygame.event.Event(pygame.KEYUP, key=MUTE_KEY))

    assert not mixer.is_muted
