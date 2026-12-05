"""Destroys its owner after a fixed time."""

import strings
from components.component import Component


class LifetimeComponent(Component):
    """Gives an object a maximum age; when it is reached the object is destroyed.

    Destroying goes through the normal GameObject lifecycle, so every
    system that holds the object drops it on its own: the PhysicsSystem
    purges destroyed objects, the scene's collection removes them. This
    component needs to know about neither.

    Counted in fixed physics steps, so a projectile's range (speed x
    lifetime) is exactly the same at any frame rate.
    """

    def __init__(self, lifetime: float) -> None:
        super().__init__()
        if lifetime < 0:
            raise ValueError(strings.DURATION_NEGATIVE.format(duration=lifetime))
        self._lifetime = lifetime
        self._age = 0.0

    @property
    def age(self) -> float:
        return self._age

    @property
    def remaining(self) -> float:
        return max(0.0, self._lifetime - self._age)

    def fixed_update(self, step: float) -> None:
        self._age += step
        if self._age >= self._lifetime:
            self.game_object.destroy()
