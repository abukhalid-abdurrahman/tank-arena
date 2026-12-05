"""Dust, track marks and engine sound components, driven by a plain GameObject with a rigid body."""

import random

import pygame
import pytest
from pygame.math import Vector2

from components.audio_component import AudioComponent
from components.dust_component import DustComponent
from components.engine_sound_component import EngineSoundComponent
from components.rigid_body_component import RigidBodyComponent
from components.track_marks_component import TrackMarksComponent
from game_objects.game_object import GameObject
from resources.asset_catalog import SoundId
from settings import DustSettings, EngineSoundSettings

FULL_SPEED = 200.0
FULL_TURN_RATE = 100.0
FRAME = 1 / 60
MIXER_PARAMETERS = (44100, -16, 2)


def moving_object(speed=0.0, rotation=0.0):
    game_object = GameObject(position=(100, 100), rotation=rotation)
    body = game_object.add_component(RigidBodyComponent(mass=1.0))
    body.velocity = Vector2(0, -speed)
    return game_object


def run_frames(game_object, seconds, move=True):
    """Update the object for ``seconds``; optionally move it by its velocity like physics would."""
    body = game_object.get_component(RigidBodyComponent)
    for _ in range(round(seconds / FRAME)):
        if move:
            game_object.transform.translate(body.velocity * FRAME)
        game_object.update(FRAME)


# --- Dust ---------------------------------------------------------------------------------------

DUST = DustSettings(max_particles=200, emission_rate=30, min_speed=20, lifetime=10.0)


def with_dust(speed):
    game_object = moving_object(speed)
    frames = [pygame.Surface((4, 4)) for _ in range(3)]
    dust = game_object.add_component(DustComponent(frames, DUST, FULL_SPEED, rng=random.Random(1)))
    return game_object, dust


def test_no_dust_while_standing_still():
    game_object, dust = with_dust(speed=0)

    run_frames(game_object, 1.0)

    assert dust.particles.alive_count == 0


def test_no_dust_below_the_minimum_speed():
    game_object, dust = with_dust(speed=DUST.min_speed - 1)

    run_frames(game_object, 1.0)

    assert dust.particles.alive_count == 0


@pytest.mark.parametrize(("speed", "expected_per_second"), [(FULL_SPEED, 30), (FULL_SPEED / 2, 15), (FULL_SPEED * 2, 30)])
def test_dust_emission_scales_with_speed_up_to_full_speed(speed, expected_per_second):
    game_object, dust = with_dust(speed)

    run_frames(game_object, 2.0)

    assert dust.particles.alive_count == pytest.approx(expected_per_second * 2, abs=1)


def test_dust_appears_behind_the_tracks_in_world_space():
    game_object, dust = with_dust(FULL_SPEED)
    run_frames(game_object, 0.5)
    tank_y = game_object.transform.position.y

    # Driving up (negative y): dust is left behind, below the tank's current position.
    assert all(particle.position.y > tank_y for particle in dust.particles.alive_particles())


def test_dust_is_cleared_when_the_object_is_destroyed():
    game_object, dust = with_dust(FULL_SPEED)
    run_frames(game_object, 0.5)

    game_object.destroy()

    assert dust.particles.alive_count == 0


# --- Track marks --------------------------------------------------------------------------------

class RecordingGround:
    def __init__(self):
        self.stamps = []

    def stamp(self, image, center, rotation_degrees):
        self.stamps.append((Vector2(center), rotation_degrees))


def with_track_marks(speed, spacing=10.0):
    game_object = moving_object(speed)
    ground = RecordingGround()
    game_object.add_component(TrackMarksComponent(ground, pygame.Surface((4, 4)), spacing))
    return game_object, ground


def test_track_marks_follow_distance_travelled():
    game_object, ground = with_track_marks(speed=60)

    run_frames(game_object, 1.0)  # 60 px at 10 px spacing

    assert len(ground.stamps) == pytest.approx(6, abs=1)


def test_no_track_marks_without_movement_even_while_turning():
    game_object, ground = with_track_marks(speed=0)

    for _ in range(60):
        game_object.transform.rotate(3)
        game_object.update(FRAME)

    assert ground.stamps == []


def test_track_mark_density_is_the_same_at_any_speed():
    slow, slow_ground = with_track_marks(speed=50)
    fast, fast_ground = with_track_marks(speed=100)

    run_frames(slow, 2.0)  # 100 px
    run_frames(fast, 1.0)  # 100 px

    assert len(slow_ground.stamps) == pytest.approx(len(fast_ground.stamps), abs=1)


# --- Engine sound -------------------------------------------------------------------------------

ENGINE = EngineSoundSettings(idle_volume=0.1, max_volume=0.5, tracks_max_volume=0.4, volume_change_rate=100.0)


class FakeChannel:
    def __init__(self):
        self.volume = None
        self.state = "playing"

    def set_volume(self, volume):
        self.volume = volume

    def pause(self):
        self.state = "paused"

    def unpause(self):
        self.state = "playing"

    def stop(self):
        self.state = "stopped"


class FakeLoopingSound:
    def __init__(self):
        self.channel = FakeChannel()

    def play(self, loops=0):
        return self.channel


class FakeSoundSource:
    def __init__(self):
        self.sounds = {}

    def get_sound(self, sound_id):
        return self.sounds.setdefault(sound_id, FakeLoopingSound())

    def channel(self, sound_id):
        return self.sounds[sound_id].channel


@pytest.fixture
def mixer_available(monkeypatch):
    monkeypatch.setattr(pygame.mixer, "get_init", lambda: MIXER_PARAMETERS)


def with_engine(speed=0.0, turn_rate=0.0):
    game_object = moving_object(speed)
    game_object.get_component(RigidBodyComponent).angular_velocity = turn_rate
    source = FakeSoundSource()
    game_object.add_component(AudioComponent(source))
    engine = game_object.add_component(EngineSoundComponent(ENGINE, FULL_SPEED, FULL_TURN_RATE))
    return game_object, engine, source


def test_engine_idles_quietly_while_standing_still(mixer_available):
    game_object, engine, source = with_engine()

    run_frames(game_object, 0.5, move=False)

    assert engine.effort == 0
    assert source.channel(ENGINE.engine_sound).volume == pytest.approx(ENGINE.idle_volume)
    assert source.channel(ENGINE.tracks_sound).volume == 0


@pytest.mark.parametrize(
    ("speed", "turn_rate", "expected_effort"),
    [
        pytest.param(FULL_SPEED, 0, 1.0, id="full speed"),
        pytest.param(FULL_SPEED / 2, 0, 0.5, id="half speed"),
        pytest.param(0, FULL_TURN_RATE, 1.0, id="turning on the spot"),
        pytest.param(FULL_SPEED / 4, FULL_TURN_RATE / 2, 0.5, id="the harder of driving and turning"),
    ],
)
def test_engine_volume_follows_effort(mixer_available, speed, turn_rate, expected_effort):
    game_object, engine, source = with_engine(speed, turn_rate)

    run_frames(game_object, 0.5, move=False)

    assert engine.effort == pytest.approx(expected_effort)
    expected_volume = ENGINE.idle_volume + (ENGINE.max_volume - ENGINE.idle_volume) * expected_effort
    assert source.channel(ENGINE.engine_sound).volume == pytest.approx(expected_volume)
    assert source.channel(ENGINE.tracks_sound).volume == pytest.approx(ENGINE.tracks_max_volume * expected_effort)


def test_engine_volume_changes_smoothly(mixer_available):
    slow_settings = EngineSoundSettings(volume_change_rate=1.0)
    game_object = moving_object(FULL_SPEED)
    game_object.add_component(AudioComponent(FakeSoundSource()))
    engine = game_object.add_component(EngineSoundComponent(slow_settings, FULL_SPEED, FULL_TURN_RATE))

    game_object.update(0.25)

    assert engine.effort == pytest.approx(0.25)


def test_engine_loops_pause_with_the_object_and_stop_when_destroyed(mixer_available):
    game_object, _, source = with_engine(FULL_SPEED)
    run_frames(game_object, 0.1, move=False)
    channels = [source.channel(ENGINE.engine_sound), source.channel(ENGINE.tracks_sound)]

    game_object.set_active(False)
    assert [channel.state for channel in channels] == ["paused", "paused"]

    game_object.set_active(True)
    assert [channel.state for channel in channels] == ["playing", "playing"]

    game_object.destroy()
    assert [channel.state for channel in channels] == ["stopped", "stopped"]
    assert game_object.get_component(AudioComponent).looping_sounds == ()


def test_engine_is_silent_without_an_audio_device(monkeypatch):
    monkeypatch.setattr(pygame.mixer, "get_init", lambda: None)
    game_object, _, source = with_engine(FULL_SPEED)

    run_frames(game_object, 0.1, move=False)

    assert source.sounds == {}


def test_start_loop_twice_keeps_one_loop(mixer_available):
    audio = GameObject().add_component(AudioComponent(FakeSoundSource()))

    audio.start_loop(SoundId.TANK_ENGINE, 0.5)
    audio.start_loop(SoundId.TANK_ENGINE, 0.5)

    assert audio.looping_sounds == (SoundId.TANK_ENGINE,)
