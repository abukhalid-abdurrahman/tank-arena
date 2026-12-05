"""Position, rotation and scale of a GameObject in the 2D world."""

from typing import Tuple, Union

from pygame.math import Vector2

import strings
from components.component import Component

FULL_TURN_DEGREES = 360.0

# The direction a rotation of 0 degrees points to. Sprites are drawn facing
# up, and screen y grows downward, so "up" is (0, -1).
FORWARD_AT_ZERO_ROTATION = Vector2(0, -1)

VectorLike = Union[Vector2, Tuple[float, float]]


class TransformComponent(Component):
    """Spatial data of an object: the single source of truth for where it is and where it faces.

    Conventions (used by every other component):

    * ``position`` is the object's **center**, in world pixels, with y growing
      downward (the same as screen coordinates).
    * ``rotation`` is in **degrees, clockwise, 0 = facing up**, always kept
      in [0, 360). Degrees are easier to read in config and tests than radians.
      pygame's Vector2.rotate also works in degrees.
    * ``scale`` has independent x and y factors; both must be positive.

    The transform knows nothing about rendering. The SpriteComponent reads it
    to draw, and future movement code will change it, so the two never hold
    their own copies of position or rotation.
    """

    def __init__(
        self,
        position: VectorLike = (0.0, 0.0),
        rotation: float = 0.0,
        scale: VectorLike = (1.0, 1.0),
    ) -> None:
        super().__init__()
        self._position = Vector2(position)
        self._rotation = 0.0
        self._scale = Vector2(1.0, 1.0)
        self.rotation = rotation
        self.scale = scale

    @property
    def position(self) -> Vector2:
        return self._position

    @position.setter
    def position(self, value: VectorLike) -> None:
        # Copy, so two transforms never share one mutable Vector2 by accident
        # (e.g. two tanks spawned from the same config point).
        self._position = Vector2(value)

    @property
    def rotation(self) -> float:
        return self._rotation

    @rotation.setter
    def rotation(self, degrees: float) -> None:
        # Normalizing keeps 370 and 10 the same angle, so comparisons and
        # render caching behave predictably.
        self._rotation = degrees % FULL_TURN_DEGREES

    @property
    def scale(self) -> Vector2:
        return self._scale

    @scale.setter
    def scale(self, value: VectorLike) -> None:
        scale = Vector2(value)
        if scale.x <= 0 or scale.y <= 0:
            raise ValueError(strings.SCALE_NOT_POSITIVE.format(scale=tuple(scale)))
        self._scale = scale

    @property
    def forward(self) -> Vector2:
        """Unit vector of the direction the object faces."""
        # Vector2.rotate turns counter-clockwise in math axes. With y pointing
        # down on screen, that is clockwise, which matches our rotation convention.
        return FORWARD_AT_ZERO_ROTATION.rotate(self._rotation)

    def translate(self, offset: VectorLike) -> None:
        """Move by ``offset`` world pixels."""
        self._position += Vector2(offset)

    def rotate(self, degrees: float) -> None:
        """Turn clockwise by ``degrees`` (negative turns counter-clockwise)."""
        self.rotation = self._rotation + degrees
