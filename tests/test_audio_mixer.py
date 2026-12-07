"""AudioMixer with a fake pygame mixer: playback, loops, volumes, mute and music."""

import pytest

from audio.audio_mixer import AudioMixer
from audio_fakes import FakeMixerBackend, FakeSounds, make_mixer, music_path
from resources.asset_catalog import MusicId, SoundId
from settings import AudioSettings

SHOT, IMPACT, ENGINE = SoundId.TANK_SHOOTING, SoundId.PROJECTILE_IMPACT, SoundId.TANK_ENGINE


def test_mixer_reserves_the_configured_number_of_channels():
    _, backend = make_mixer(channels=24)

    assert backend.channel_count == 24


def test_one_shot_plays_on_a_channel_at_the_effects_volume():
    mixer, backend = make_mixer(effects_volume=0.5)

    mixer.play(SHOT, volume=0.8)

    (channel,) = backend.playing()
    assert channel.sound is SHOT and channel.loops == 0
    assert channel.volume == pytest.approx(0.4)


def test_simultaneous_sounds_play_on_separate_channels():
    mixer, backend = make_mixer()

    mixer.play(SHOT)
    mixer.play(IMPACT)
    mixer.play(SHOT)

    assert [channel.sound for channel in backend.playing()] == [SHOT, IMPACT, SHOT]


def test_when_every_channel_is_busy_a_new_sound_is_skipped_instead_of_cutting_another_off():
    mixer, backend = make_mixer(free_channels=1)
    engine = mixer.start_loop(ENGINE, 0.5)

    mixer.play(SHOT)

    assert [channel.sound for channel in backend.playing()] == [ENGINE]
    assert engine is not None


def test_loops_repeat_until_stopped_and_are_controlled_independently():
    mixer, backend = make_mixer(effects_volume=1.0)
    first = mixer.start_loop(ENGINE, 0.2)
    second = mixer.start_loop(ENGINE, 0.2)

    first.set_volume(0.9)
    second.stop()

    first_channel, second_channel = backend.channels
    assert first_channel.loops == -1 and first_channel.volume == pytest.approx(0.9)
    assert second_channel.state == "stopped"
    assert mixer.active_loops == 1


def test_mute_silences_everything_and_unmute_restores_the_chosen_volumes():
    mixer, backend = make_mixer(effects_volume=0.5, music_volume=0.4)
    engine = mixer.start_loop(ENGINE, 0.6)
    mixer.play_music(MusicId.BACKGROUND)

    mixer.set_muted(True)
    assert backend.channels[0].volume == 0 and backend.music.volume == 0
    mixer.play(SHOT)
    assert backend.channels[1].volume == 0

    mixer.toggle_mute()
    assert backend.channels[0].volume == pytest.approx(0.3)
    assert backend.music.volume == pytest.approx(0.4)
    assert engine.volume == 0.6 and mixer.effects_volume == 0.5


def test_changing_effects_volume_updates_running_loops():
    mixer, backend = make_mixer(effects_volume=1.0)
    mixer.start_loop(ENGINE, 0.5)

    mixer.set_effects_volume(0.2)

    assert backend.channels[0].volume == pytest.approx(0.1)


def test_changing_music_volume_updates_the_playing_track():
    mixer, backend = make_mixer(music_volume=0.5)
    mixer.play_music(MusicId.BACKGROUND)

    mixer.set_music_volume(0.1)

    assert backend.music.volume == pytest.approx(0.1)


@pytest.mark.parametrize(("requested", "stored"), [(-0.5, 0.0), (1.7, 1.0), (0.3, 0.3)])
def test_volumes_are_clamped_to_the_valid_range(requested, stored):
    mixer, _ = make_mixer()

    mixer.set_effects_volume(requested)
    mixer.set_music_volume(requested)

    assert (mixer.effects_volume, mixer.music_volume) == (stored, stored)


def test_starting_muted_from_settings():
    mixer, backend = make_mixer(muted=True)

    mixer.play(SHOT)

    assert mixer.is_muted and backend.channels[0].volume == 0


def test_music_starts_looping_with_a_fade_at_the_music_volume():
    mixer, backend = make_mixer(music_volume=0.3, music_fade_duration=0.5)

    mixer.play_music(MusicId.BACKGROUND)

    assert backend.music.calls == [("load", "music/BACKGROUND"), ("play", -1, 500)]
    assert backend.music.volume == pytest.approx(0.3)


def test_requesting_the_current_track_again_does_not_restart_it():
    mixer, backend = make_mixer()
    mixer.play_music(MusicId.BACKGROUND)

    mixer.play_music(MusicId.BACKGROUND)

    assert [call[0] for call in backend.music.calls] == ["load", "play"]


def test_requesting_silence_fades_the_music_out():
    mixer, backend = make_mixer(music_fade_duration=1.0)
    mixer.play_music(MusicId.BACKGROUND)

    mixer.play_music(None)

    assert backend.music.calls[-1] == ("fadeout", 1000)
    assert mixer.current_music is None


def test_sounds_come_from_the_shared_sound_source():
    sounds = FakeSounds()
    mixer = AudioMixer(AudioSettings(), sounds, music_path, enabled=True, backend=FakeMixerBackend())

    mixer.play(SHOT)
    mixer.start_loop(ENGINE, 1.0)

    # The mixer never loads files: it asks the source (the ResourceManager's cache).
    assert sounds.loads == [SHOT, ENGINE]


def test_without_an_audio_device_everything_is_a_silent_no_op():
    mixer, backend = make_mixer(enabled=False)

    mixer.play(SHOT)
    loop = mixer.start_loop(ENGINE, 1.0)
    mixer.play_music(MusicId.BACKGROUND)
    mixer.toggle_mute()

    assert loop is None
    assert backend.channels == [] and backend.music.calls == [] and backend.channel_count is None


# --- Game pause -------------------------------------------------------------------------


def test_pausing_the_game_freezes_every_sound_effect_but_not_the_music():
    mixer, backend = make_mixer()
    mixer.play_music(MusicId.BACKGROUND)
    mixer.start_loop(ENGINE, 0.5)
    mixer.play(SHOT)
    music_calls = list(backend.music.calls)

    mixer.pause_effects()

    assert mixer.effects_paused
    assert [channel.state for channel in backend.channels] == ["paused", "paused"]
    assert backend.music.calls == music_calls  # the music is left alone


def test_resuming_continues_every_frozen_sound():
    mixer, backend = make_mixer()
    mixer.start_loop(ENGINE, 0.5)
    mixer.play(SHOT)
    mixer.pause_effects()

    mixer.resume_effects()

    assert not mixer.effects_paused
    assert [channel.state for channel in backend.channels] == ["playing", "playing"]


def test_a_loop_its_owner_paused_stays_paused_after_the_game_resumes():
    mixer, backend = make_mixer()
    parked = mixer.start_loop(ENGINE, 0.5)
    mixer.start_loop(ENGINE, 0.5)
    parked.pause()  # e.g. its object was deactivated

    mixer.pause_effects()
    mixer.resume_effects()

    assert [channel.state for channel in backend.channels] == ["paused", "playing"]


def test_a_loop_resumed_by_its_owner_during_the_game_pause_waits_for_the_game():
    mixer, backend = make_mixer()
    loop = mixer.start_loop(ENGINE, 0.5)
    loop.pause()
    mixer.pause_effects()

    loop.resume()
    assert backend.channels[0].state == "paused"

    mixer.resume_effects()
    assert backend.channels[0].state == "playing"


def test_pausing_or_resuming_twice_changes_nothing():
    mixer, backend = make_mixer()
    mixer.start_loop(ENGINE, 0.5)

    mixer.resume_effects()
    mixer.pause_effects()
    mixer.pause_effects()

    assert backend.channels[0].state == "paused" and mixer.effects_paused
