import pytest

from audio_fakes import make_mixer
from components.audio_component import AudioComponent
from game_objects.game_object import GameObject
from resources.asset_catalog import SoundId

ENGINE, TRACKS = SoundId.TANK_ENGINE, SoundId.TANK_MOVEMENT


def attached_audio(mixer):
    return GameObject().add_component(AudioComponent(mixer))


def test_play_goes_through_the_mixer():
    mixer, backend = make_mixer()

    attached_audio(mixer).play(SoundId.TANK_SHOOTING)

    assert [channel.sound for channel in backend.playing()] == [SoundId.TANK_SHOOTING]


def test_starting_the_same_loop_twice_keeps_one_loop():
    mixer, backend = make_mixer()
    audio = attached_audio(mixer)

    audio.start_loop(ENGINE, 0.5)
    audio.start_loop(ENGINE, 0.5)

    assert audio.looping_sounds == (ENGINE,)
    assert len(backend.channels) == 1


def test_loop_volume_is_relative_to_the_effects_volume():
    mixer, backend = make_mixer(effects_volume=0.5)
    audio = attached_audio(mixer)
    audio.start_loop(ENGINE, 0.2)

    audio.set_loop_volume(ENGINE, 0.8)

    assert backend.channels[0].volume == pytest.approx(0.4)


def test_loops_pause_with_the_object_and_stop_when_it_is_destroyed():
    mixer, backend = make_mixer()
    game_object = GameObject()
    audio = game_object.add_component(AudioComponent(mixer))
    audio.start_loop(ENGINE, 0.5)
    audio.start_loop(TRACKS, 0.0)

    game_object.set_active(False)
    assert [channel.state for channel in backend.channels] == ["paused", "paused"]

    game_object.set_active(True)
    assert [channel.state for channel in backend.channels] == ["playing", "playing"]

    game_object.destroy()
    assert [channel.state for channel in backend.channels] == ["stopped", "stopped"]
    assert audio.looping_sounds == () and mixer.active_loops == 0


def test_two_objects_have_independent_loops():
    mixer, backend = make_mixer()
    first, second = attached_audio(mixer), attached_audio(mixer)
    first.start_loop(ENGINE, 0.1)
    second.start_loop(ENGINE, 0.1)

    first.stop_loop(ENGINE)

    assert [channel.state for channel in backend.channels] == ["stopped", "playing"]


def test_silent_without_an_audio_device():
    mixer, backend = make_mixer(enabled=False)
    audio = attached_audio(mixer)

    audio.play(SoundId.EXPLOSION)
    audio.start_loop(ENGINE, 0.5)

    assert backend.channels == [] and audio.looping_sounds == ()
