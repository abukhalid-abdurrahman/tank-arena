"""Pixel-precise collision between two placed masks.

``pygame.mask.Mask.overlap`` answers "do these pixels touch?" in C, which is
fast, but a collision response also needs to know *which way* and *how
far* to push. Masks have no edges or axes to run SAT on, so both are
estimated from the overlap itself:

* **Normal**: how the overlapping area changes when the second mask is
  nudged one pixel left/right and up/down (a finite-difference
  gradient). Moving against the gradient shrinks the overlap fastest, so
  that direction is the push that separates the shapes. A tank driving
  into the round side of a rock is pushed out sideways along the rock's
  outline, which is exactly what makes it slide around the pile instead
  of sticking to a box corner.
* **Depth**: the second mask is stepped along the normal one pixel at a
  time until nothing overlaps. Stepping, rather than a binary search, is
  correct even for concave outlines, where the overlap does not shrink
  steadily. It runs only for pairs that really overlap, and a resolved
  contact is a pixel or two deep, so it is a handful of C calls.

The trade-off against SAT: precision is one pixel, not sub-pixel. For
an irregular rock that is far better than a rectangle that blocks tanks
in mid-air.
"""

from typing import Optional

import pygame
from pygame.math import Vector2

from physics.collision_detection import Contact
from physics.shapes import PixelPosition, PlacedMask

# Used when the overlap is perfectly symmetric and no direction is better than another.
_FALLBACK_NORMAL = Vector2(0, -1)


def detect_mask_collision(first: PlacedMask, second: PlacedMask) -> Optional[Contact]:
    """Return the Contact (normal from ``first`` toward ``second``) if any pixels overlap."""
    offset = _offset(first, second)
    if first.mask.overlap(second.mask, offset) is None:
        return None
    normal = _separation_normal(first, second, offset)
    return Contact(normal=normal, depth=float(_penetration_depth(first.mask, second.mask, offset, normal)))


def mask_contact_point(first: PlacedMask, second: PlacedMask) -> Optional[Vector2]:
    """World position of the centroid of the overlapping pixels, or None if they do not overlap."""
    overlap = first.mask.overlap_mask(second.mask, _offset(first, second))
    if overlap.count() == 0:
        return None
    centroid_x, centroid_y = overlap.centroid()
    return Vector2(first.top_left[0] + centroid_x, first.top_left[1] + centroid_y)


def _offset(first: PlacedMask, second: PlacedMask) -> PixelPosition:
    """Where ``second`` sits relative to ``first``, as pygame's overlap functions expect."""
    return second.top_left[0] - first.top_left[0], second.top_left[1] - first.top_left[1]


def _separation_normal(first: PlacedMask, second: PlacedMask, offset: PixelPosition) -> Vector2:
    x, y = offset

    def area(dx: int, dy: int) -> int:
        return first.mask.overlap_area(second.mask, (x + dx, y + dy))

    gradient = Vector2(area(1, 0) - area(-1, 0), area(0, 1) - area(0, -1))
    if gradient.length_squared() > 0:
        return (-gradient).normalize()
    # Symmetric overlap (e.g. one mask centered inside the other): push apart along the line between centroids.
    between = _centroid(second) - _centroid(first)
    return between.normalize() if between.length_squared() > 0 else Vector2(_FALLBACK_NORMAL)


def _centroid(placed: PlacedMask) -> Vector2:
    if placed.mask.count() == 0:
        return Vector2(placed.top_left)
    centroid_x, centroid_y = placed.mask.centroid()
    return Vector2(placed.top_left[0] + centroid_x, placed.top_left[1] + centroid_y)


def _penetration_depth(
    first: pygame.mask.Mask, second: pygame.mask.Mask, offset: PixelPosition, normal: Vector2
) -> int:
    """Pixels ``second`` must move along ``normal`` until it no longer overlaps ``first``."""
    # Moving by the sum of both sizes separates any two masks, so the loop always ends.
    limit = sum(first.get_size()) + sum(second.get_size())
    for distance in range(1, limit + 1):
        shifted = (offset[0] + round(normal.x * distance), offset[1] + round(normal.y * distance))
        if first.overlap(second, shifted) is None:
            return distance
    return limit
