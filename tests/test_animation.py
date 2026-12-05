"""Clip timing, frame placement and self-cleaning effect objects."""

import pygame
import pytest
from pygame.math import Vector2

from components.animation_component import AnimationComponent
from effects.animation import AnimationClip, AnimationPlayer, draw_frame
from game_objects.game_object import GameObject
from resources.animation_atlas import ART_FACES_RIGHT, FrameAnchor

FRAME_DURATION = 0.1


def make_clip(frame_count=3, **options):
    frames = tuple(pygame.Surface((10, 4), pygame.SRCALPHA) for _ in range(frame_count))
    for frame in frames:
        frame.fill((255, 255, 255, 255))
    return AnimationClip(frames=frames, frame_duration=FRAME_DURATION, **options)


@pytest.mark.parametrize(("elapsed", "expected_frame"), [(0.0, 0), (0.09, 0), (0.1, 1), (0.25, 2)])
def test_player_shows_the_frame_for_the_elapsed_time(elapsed, expected_frame):
    player = AnimationPlayer(make_clip(), autoplay=True)

    player.advance(elapsed)

    assert player.frame_index == expected_frame


@pytest.mark.parametrize("step", [1 / 30, 1 / 60, 1 / 144], ids=["30 FPS", "60 FPS", "144 FPS"])
def test_playback_takes_the_same_time_at_any_frame_rate(step):
    player = AnimationPlayer(make_clip(), autoplay=True)
    frames_seen, elapsed = [], 0.0

    while player.is_playing:
        frames_seen.append(player.frame_index)
        player.advance(step)
        elapsed += step

    # The clip lasts 0.3 s however the time is sliced (it ends within one frame of that).
    assert 0.3 <= elapsed + 1e-9 < 0.3 + step
    assert sorted(set(frames_seen)) == [0, 1, 2]
    assert frames_seen == sorted(frames_seen)  # frames only ever move forward


def test_clip_maps_any_elapsed_time_to_a_frame_and_holds_the_last_one():
    clip = make_clip()

    assert [clip.frame_index_at(elapsed) for elapsed in (0.0, 0.1, 0.2, 5.0)] == [0, 1, 2, 2]


def test_player_stops_after_the_last_frame_has_been_shown():
    player = AnimationPlayer(make_clip(), autoplay=True)

    player.advance(0.29)
    assert player.is_playing

    player.advance(0.01)
    assert not player.is_playing


def test_player_waits_for_play_and_restarts_on_replay():
    player = AnimationPlayer(make_clip())
    player.advance(1.0)
    assert not player.is_playing

    player.play()
    player.advance(0.15)
    player.play()

    assert player.is_playing and player.frame_index == 0


def test_clip_without_frames_is_rejected():
    with pytest.raises(ValueError, match="at least one frame"):
        AnimationClip(frames=(), frame_duration=FRAME_DURATION)


def opaque_columns(surface):
    width, height = surface.get_size()
    return [x for x in range(width) if any(surface.get_at((x, y)).a for y in range(height))]


def test_centered_frame_is_drawn_around_the_position():
    surface = pygame.Surface((100, 100), pygame.SRCALPHA)
    clip = make_clip()

    draw_frame(surface, clip.frames[0], Vector2(50, 50), 0.0, clip)

    columns = opaque_columns(surface)
    assert (columns[0], columns[-1]) == (45, 54)


def test_back_anchored_frame_starts_at_the_position_and_extends_forward():
    surface = pygame.Surface((100, 100), pygame.SRCALPHA)
    # Art pointing right, drawn pointing right: the frame grows rightwards from x=50.
    clip = make_clip(facing_degrees=ART_FACES_RIGHT, anchor=FrameAnchor.BACK)

    draw_frame(surface, clip.frames[0], Vector2(50, 50), ART_FACES_RIGHT, clip)

    columns = opaque_columns(surface)
    assert (columns[0], columns[-1]) == (50, 59)


def test_effect_object_destroys_itself_when_its_animation_ends():
    effect = GameObject(position=(10, 10))
    effect.add_component(AnimationComponent(make_clip()))

    effect.update(0.2)
    assert not effect.is_destroyed

    effect.update(0.1)
    assert effect.is_destroyed
