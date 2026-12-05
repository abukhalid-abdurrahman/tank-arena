"""Where a shot leaves a weapon and which way it travels."""

from dataclasses import dataclass

from pygame.math import Vector2

from components.transform_component import TransformComponent


@dataclass(frozen=True)
class MuzzlePose:
    position: Vector2
    direction_degrees: float

    @property
    def direction(self) -> Vector2:
        """Unit vector of the shot direction (0 degrees = up, clockwise)."""
        return Vector2(0, -1).rotate(self.direction_degrees)


def muzzle_pose(transform: TransformComponent, local_offset: Vector2) -> MuzzlePose:
    """The muzzle in world space, from an offset in the shooter's own (local) coordinates.

    The offset is defined as if the shooter faced up (0 degrees). Rotating
    it by the shooter's current rotation keeps the barrel tip at the front
    of the tank however the tank is turned. The shot direction is simply
    the way the shooter faces at that moment.
    """
    return MuzzlePose(
        position=transform.position + local_offset.rotate(transform.rotation),
        direction_degrees=transform.rotation,
    )
