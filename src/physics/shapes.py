"""Collision shapes: pure geometry, no knowledge of detection or response.

A shape only answers "which points do I occupy at this pose?". Detection
(``collision_detection``) and response (``collision_response``) work on
those points. Adding a shape later (e.g. a circle for round rocks) means
adding a shape class and a detection routine for it, without touching
the response code or any component.
"""

from dataclasses import dataclass
from typing import List

from pygame.math import Vector2

Polygon = List[Vector2]


@dataclass(frozen=True)
class RectangleShape:
    """A rectangle centered on its pose; it rotates with it (an oriented bounding box).

    One rectangle fits both rotated tank hulls and axis-aligned arena
    obstacles (walls, crates, buildings), which is why it is the first
    and currently only shape.
    """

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
