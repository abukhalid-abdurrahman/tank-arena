import pygame

from components.audio_component import AudioComponent
from game_objects.game_object import GameObject
from resources.asset_catalog import SoundId

MIXER_PARAMETERS = (44100, -16, 2)


class FakeSound:
    def __init__(self):
        self.play_count = 0

    def play(self):
        self.play_count += 1


class FakeSoundSource:
    def __init__(self):
        self.sounds = {}

    def get_sound(self, sound_id):
        return self.sounds.setdefault(sound_id, FakeSound())


def attached_audio(source):
    return GameObject().add_component(AudioComponent(source))


def test_play_fetches_the_sound_from_the_source_and_plays_it(monkeypatch):
    monkeypatch.setattr(pygame.mixer, "get_init", lambda: MIXER_PARAMETERS)
    source = FakeSoundSource()
    audio = attached_audio(source)

    audio.play(SoundId.TANK_SHOOTING)
    audio.play(SoundId.TANK_SHOOTING)

    assert source.sounds[SoundId.TANK_SHOOTING].play_count == 2


def test_play_is_silent_without_an_audio_device(monkeypatch):
    monkeypatch.setattr(pygame.mixer, "get_init", lambda: None)
    source = FakeSoundSource()

    attached_audio(source).play(SoundId.EXPLOSION)

    assert source.sounds == {}
