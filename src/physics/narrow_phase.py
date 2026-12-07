"""Narrow phase: the exact overlap test for one pair, chosen by the kinds of shape involved.

The PhysicsSystem's step and its ``overlapping`` query both come through
here, so a spot that the query reports free is free for the simulation
too, whatever shapes are involved.

The dispatch is a single rule, not a table of every shape pair:

* two rectangles -> SAT on their polygons (exact, sub-pixel),
* anything involving a pixel mask -> both shapes as masks (a rectangle is
  rasterized for the test) and pixel overlap.

A third shape (a circle, say) would add one rule here.
"""

from typing import Optional

from pygame.math import Vector2

from physics.collision_detection import Contact, contact_point, detect_polygon_collision, polygon_center
from physics.mask_collision import detect_mask_collision, mask_contact_point
from physics.shapes import PlacedShape


def detect_collision(first: PlacedShape, second: PlacedShape) -> Optional[Contact]:
    """Return the Contact (normal from ``first`` toward ``second``) if the shapes overlap."""
    if first.is_pixel_precise or second.is_pixel_precise:
        return detect_mask_collision(first.mask(), second.mask())
    return detect_polygon_collision(first.polygon(), second.polygon())


def estimate_contact_point(first: PlacedShape, second: PlacedShape) -> Vector2:
    """Where two overlapping shapes touch, in world space (used to place impact effects)."""
    if first.is_pixel_precise or second.is_pixel_precise:
        point = mask_contact_point(first.mask(), second.mask())
        if point is not None:
            return point
        return (polygon_center(first.polygon()) + polygon_center(second.polygon())) / 2
    return contact_point(first.polygon(), second.polygon())
