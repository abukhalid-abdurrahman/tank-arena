"""The rectangular edge of the world that bodies must stay inside."""

from dataclasses import dataclass
from typing import Tuple

from pygame.math import Vector2

from physics.collision_detection import Bounds


@dataclass(frozen=True)
class WorldBounds:
    """An axis-aligned world rectangle, provided by whoever owns the world (a scene).

    The physics system does not know the window size. A scene passes the
    bounds it wants, so a future scrolling arena could pass something
    larger than the screen.
    """

    left: float
    top: float
    right: float
    bottom: float

    @classmethod
    def from_size(cls, size: Tuple[float, float]) -> "WorldBounds":
        width, height = size
        return cls(left=0.0, top=0.0, right=float(width), bottom=float(height))

    def correction_for(self, occupied: Bounds) -> Vector2:
        """The smallest offset that moves ``occupied`` fully inside the world (zero if already inside).

        Using the collider's occupied box (built from its *rotated* corners)
        keeps the whole hull on screen, not just the tank's center point.
        """
        return Vector2(
            _axis_correction(occupied.left, occupied.right, self.left, self.right),
            _axis_correction(occupied.top, occupied.bottom, self.top, self.bottom),
        )


def _axis_correction(low: float, high: float, world_low: float, world_high: float) -> float:
    if low < world_low:
        return world_low - low
    if high > world_high:
        return world_high - high
    return 0.0
