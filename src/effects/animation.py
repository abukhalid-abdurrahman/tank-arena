"""Frame animation: clip data, playback timing and drawing a frame.

Three small pieces with separate jobs:

* ``AnimationClip``: immutable data (frames, timing, how to place them),
  prepared once and shared by every effect that plays it.
* ``AnimationPlayer``: pure timing. It turns elapsed time into a frame
  index and knows when a one-shot animation is over. No pygame calls, so
  it is fully testable.
* ``draw_frame``: the only part that touches pygame. It rotates a frame
  and places its anchor point on a position.

Keeping timing apart from drawing is what lets the same player drive an
effect that is its own GameObject (explosions) and one that is drawn by a
component of another object (the muzzle flash on a tank).
"""

from dataclasses import dataclass
from typing import Sequence

import pygame
from pygame.math import Vector2

import strings
from math_utils import TIME_EPSILON
from resources.animation_atlas import ART_FACES_UP, FrameAnchor

DIRECTION_UP = Vector2(0, -1)


@dataclass(frozen=True)
class AnimationClip:
    frames: Sequence[pygame.Surface]
    frame_duration: float
    # The direction the artwork points (0 = up). Drawing at direction D
    # rotates the frame by D - facing_degrees.
    facing_degrees: float = ART_FACES_UP
    anchor: FrameAnchor = FrameAnchor.CENTER

    def __post_init__(self) -> None:
        if not self.frames:
            raise ValueError(strings.ANIMATION_WITHOUT_FRAMES)

    @property
    def duration(self) -> float:
        return len(self.frames) * self.frame_duration

    def frame_index_at(self, elapsed: float) -> int:
        """Which frame is showing ``elapsed`` seconds into the clip (the last one once it is over).

        The one place that maps time to a frame. AnimationPlayer uses it for
        effects, DustComponent for each particle's age.
        """
        frame = int((elapsed + TIME_EPSILON) / self.frame_duration)
        return min(frame, len(self.frames) - 1)

    def frame_at(self, elapsed: float) -> pygame.Surface:
        return self.frames[self.frame_index_at(elapsed)]


class AnimationPlayer:
    """Plays a clip once: which frame to show now, and whether it has finished.

    Starts stopped (``is_playing`` is False) until ``play()`` is called,
    unless ``autoplay`` is set. ``play()`` while playing restarts the clip,
    which is what a muzzle flash needs when shots come quickly.
    """

    def __init__(self, clip: AnimationClip, autoplay: bool = False) -> None:
        self._clip = clip
        self._elapsed = 0.0
        self._playing = autoplay

    @property
    def clip(self) -> AnimationClip:
        return self._clip

    @property
    def is_playing(self) -> bool:
        return self._playing

    @property
    def frame_index(self) -> int:
        return self._clip.frame_index_at(self._elapsed)

    @property
    def current_frame(self) -> pygame.Surface:
        return self._clip.frame_at(self._elapsed)

    def play(self) -> None:
        self._elapsed = 0.0
        self._playing = True

    def advance(self, delta_time: float) -> None:
        """Move time forward; stops playing once the last frame has had its full duration."""
        if not self._playing:
            return
        self._elapsed += delta_time
        if self._elapsed >= self._clip.duration - TIME_EPSILON:
            self._playing = False


def draw_frame(
    surface: pygame.Surface,
    frame: pygame.Surface,
    position: Vector2,
    direction_degrees: float,
    clip: AnimationClip,
) -> None:
    """Draw ``frame`` so that its anchor sits on ``position`` and the art points along ``direction_degrees``."""
    rotation = direction_degrees - clip.facing_degrees
    # pygame rotates counter-clockwise for positive angles; our convention is clockwise.
    image = pygame.transform.rotate(frame, -rotation) if rotation else frame
    center = Vector2(position) - _anchor_offset(frame, clip).rotate(rotation)
    surface.blit(image, image.get_rect(center=(round(center.x), round(center.y))))


def _anchor_offset(frame: pygame.Surface, clip: AnimationClip) -> Vector2:
    """Offset from the frame's center to its anchor point, in the frame's own (unrotated) space."""
    if clip.anchor is FrameAnchor.CENTER:
        return Vector2()
    # BACK: the edge opposite the direction the art points. Half the frame's
    # extent along that direction gets from the center to that edge.
    facing = DIRECTION_UP.rotate(clip.facing_degrees)
    half_extent = abs(facing.x) * frame.get_width() / 2 + abs(facing.y) * frame.get_height() / 2
    return -facing * half_extent
