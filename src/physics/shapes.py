"""Collision shapes: pure geometry, no knowledge of detection or response.

A shape only answers "which points (or pixels) do I occupy at this pose?".
Detection (``narrow_phase``) and response (``collision_response``) work on
those answers. Adding a shape means adding a shape class and a detection
routine for it, without touching the response code or any component.

Two shapes exist, because the arena needs exactly two kinds of footprint:

* ``RectangleShape``: tank hulls, shells, bonuses, walls, crates, barrels.
  Cheap, exact for boxy things, and the Separating Axis Theorem gives a
  precise normal and depth.
* ``MaskShape``: the pile of rocks, whose outline is irregular. A box
  around it would block tanks in the empty corners of the sprite, so the
  footprint is read from the sprite's own alpha channel instead.
"""

from dataclasses import dataclass
from typing import ClassVar, Dict, List, Tuple, Union

import pygame
from pygame.math import Vector2

Polygon = List[Vector2]
PixelPosition = Tuple[int, int]

# Alpha of the pixels a shape occupies when it is rasterized for a mask test.
_OPAQUE_WHITE = (255, 255, 255, 255)
_TRANSPARENT = (0, 0, 0, 0)
# Rotated masks are cached per whole degree: a finer angle would change at
# most a pixel or two at the arena's sprite sizes, while every distinct
# angle costs a rotated copy of the mask.
_MASK_ROTATION_STEP_DEGREES = 1
_FULL_TURN_DEGREES = 360
# Rotating a mask goes through a surface; pixels at least half opaque stay set.
_ROTATED_ALPHA_THRESHOLD = 127


@dataclass(frozen=True)
class PlacedMask:
    """A pixel mask placed in the world: ``top_left`` is the world pixel of the mask's (0, 0)."""

    mask: pygame.mask.Mask
    top_left: PixelPosition


@dataclass(frozen=True)
class RectangleShape:
    """A rectangle centered on its pose; it rotates with it (an oriented bounding box).

    One rectangle fits both rotated tank hulls and axis-aligned arena
    obstacles (walls, crates, barrels).
    """

    is_pixel_precise: ClassVar[bool] = False

    width: float
    height: float

    def world_polygon(self, center: Vector2, rotation_degrees: float) -> Polygon:
        """Corners in world space, in order around the edge, rotated clockwise by ``rotation_degrees``."""
        half_width, half_height = self.width / 2, self.height / 2
        local_corners = (
            Vector2(-half_width, -half_height),
            Vector2(half_width, -half_height),
            Vector2(half_width, half_height),
            Vector2(-half_width, half_height),
        )
        # Same convention as TransformComponent: Vector2.rotate is clockwise on screen.
        return [center + corner.rotate(rotation_degrees) for corner in local_corners]

    def world_mask(self, center: Vector2, rotation_degrees: float) -> PlacedMask:
        """The rectangle rasterized into pixels, only needed when it meets a pixel-precise shape.

        Not cached: rectangles that meet masks are mostly moving tanks and
        shells, whose pose changes every step. Rasterizing a tank-sized box
        is a single small polygon fill.
        """
        return rasterize_polygon(self.world_polygon(center, rotation_degrees))


class MaskShape:
    """A pixel-precise footprint read from a sprite's alpha channel.

    ``from_surface`` keeps every pixel whose alpha is above a threshold,
    so soft, half-transparent edges can be included or left out from
    configuration. Build it from the image *as it is drawn* (already
    scaled to its in-game size): the footprint then matches the visible
    pixels exactly, and scaling is paid once instead of per test.

    Collision tests run in two phases:

    * **Broad phase**: ``world_polygon`` is the mask's (rotated) bounding
      rectangle. The PhysicsSystem compares its axis-aligned box with the
      other collider's box, exactly as for rectangles, so distant pairs
      cost nothing extra.
    * **Narrow phase**: only for pairs whose boxes overlap, ``world_mask``
      provides the mask at its world position, and pygame's C-level
      ``Mask.overlap`` compares the actual pixels.

    Rotation is supported, and each rotated mask is built once and cached
    per whole degree. Arena obstacles never turn, so in practice the cache
    holds a single entry per obstacle type.
    """

    is_pixel_precise: ClassVar[bool] = True

    def __init__(self, mask: pygame.mask.Mask) -> None:
        self._mask = mask
        self._rotated: Dict[int, pygame.mask.Mask] = {}

    @classmethod
    def from_surface(cls, surface: pygame.Surface, alpha_threshold: int) -> "MaskShape":
        """Occupy every pixel of ``surface`` whose alpha is greater than ``alpha_threshold``."""
        return cls(pygame.mask.from_surface(surface, alpha_threshold))

    @property
    def width(self) -> float:
        return float(self._mask.get_size()[0])

    @property
    def height(self) -> float:
        return float(self._mask.get_size()[1])

    @property
    def pixel_count(self) -> int:
        return self._mask.count()

    @property
    def cached_rotations(self) -> int:
        """How many rotated masks have been built so far (observable for tests)."""
        return len(self._rotated)

    def world_polygon(self, center: Vector2, rotation_degrees: float) -> Polygon:
        """The rotated bounding rectangle of the mask: the broad-phase footprint."""
        return RectangleShape(self.width, self.height).world_polygon(center, rotation_degrees)

    def world_mask(self, center: Vector2, rotation_degrees: float) -> PlacedMask:
        mask = self._mask_at(rotation_degrees)
        width, height = mask.get_size()
        return PlacedMask(mask, (round(center.x - width / 2), round(center.y - height / 2)))

    def _mask_at(self, rotation_degrees: float) -> pygame.mask.Mask:
        angle = round(rotation_degrees / _MASK_ROTATION_STEP_DEGREES) * _MASK_ROTATION_STEP_DEGREES
        angle %= _FULL_TURN_DEGREES
        if angle == 0:
            return self._mask
        if angle not in self._rotated:
            self._rotated[angle] = _rotate_mask(self._mask, angle)
        return self._rotated[angle]


CollisionShape = Union[RectangleShape, MaskShape]


@dataclass(frozen=True)
class PlacedShape:
    """A shape at a pose: everything the narrow phase needs to test one collider."""

    shape: CollisionShape
    center: Vector2
    rotation_degrees: float

    @property
    def is_pixel_precise(self) -> bool:
        return self.shape.is_pixel_precise

    def polygon(self) -> Polygon:
        return self.shape.world_polygon(self.center, self.rotation_degrees)

    def mask(self) -> PlacedMask:
        return self.shape.world_mask(self.center, self.rotation_degrees)


def rasterize_polygon(polygon: Polygon) -> PlacedMask:
    """Fill a convex world-space polygon into a mask that covers its bounding box."""
    left = int(min(point.x for point in polygon))
    top = int(min(point.y for point in polygon))
    right = int(max(point.x for point in polygon)) + 1
    bottom = int(max(point.y for point in polygon)) + 1
    surface = pygame.Surface((max(1, right - left), max(1, bottom - top)), pygame.SRCALPHA)
    pygame.draw.polygon(surface, _OPAQUE_WHITE, [(point.x - left, point.y - top) for point in polygon])
    return PlacedMask(pygame.mask.from_surface(surface), (left, top))


def _rotate_mask(mask: pygame.mask.Mask, rotation_degrees: float) -> pygame.mask.Mask:
    surface = mask.to_surface(setcolor=_OPAQUE_WHITE, unsetcolor=_TRANSPARENT)
    # pygame rotates counter-clockwise for positive angles; our convention is clockwise.
    rotated = pygame.transform.rotate(surface, -rotation_degrees)
    return pygame.mask.from_surface(rotated, _ROTATED_ALPHA_THRESHOLD)
