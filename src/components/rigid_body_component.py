"""Physical motion state of a dynamic GameObject."""

from pygame.math import Vector2

import strings
from components.component import Component


class RigidBodyComponent(Component):
    """Velocity and mass: what makes an object *dynamic*.

    The body only holds state. The PhysicsSystem integrates it (moves
    the transform by velocity * dt) and changes it when collisions
    happen. Gameplay components (e.g. TankMovementComponent) decide what
    velocity the object *wants*.

    An object with a collider but no rigid body is static (a wall, a
    crate): the physics system never moves it. That rule replaces a
    separate "is_static" flag that could contradict the components.

    Rotation is changed through ``angular_velocity``, but collisions do
    not create spin. Arcade tanks should not tumble when they bump.
    """

    def __init__(self, mass: float) -> None:
        super().__init__()
        if mass <= 0:
            raise ValueError(strings.MASS_NOT_POSITIVE.format(mass=mass))
        self._inverse_mass = 1.0 / mass
        self.velocity = Vector2()  # px/s, world space
        self.angular_velocity = 0.0  # deg/s, clockwise positive

    @property
    def inverse_mass(self) -> float:
        """1 / mass. Collision code works with this so "immovable" is simply 0."""
        return self._inverse_mass

    @property
    def speed(self) -> float:
        return self.velocity.length()

    def stop(self) -> None:
        self.velocity = Vector2()
        self.angular_velocity = 0.0

    def on_active_changed(self, active: bool) -> None:
        # A paused object must not resume with stale momentum.
        if not active:
            self.stop()
