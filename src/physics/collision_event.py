"""What a GameObject is told when it collides with something."""

from dataclasses import dataclass
from typing import TYPE_CHECKING

from pygame.math import Vector2

if TYPE_CHECKING:
    from game_objects.game_object import GameObject


@dataclass(frozen=True)
class CollisionEvent:
    """One side's view of a collision.

    ``normal`` points from the receiving object toward ``other``, and
    ``point`` is an estimate of where the two shapes touch, in world space.
    """

    other: "GameObject"
    normal: Vector2
    depth: float
    point: Vector2
