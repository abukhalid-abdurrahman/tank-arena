"""Destroys its owner when its health runs out."""

from dataclasses import dataclass
from typing import Callable, Optional

from pygame.math import Vector2

from components.component import Component
from components.health_component import HealthChanged, HealthComponent
from game_objects.game_object import GameObject


@dataclass(frozen=True)
class Destroyed:
    """Published once, when the object is destroyed (Observer pattern)."""

    game_object: GameObject
    position: Vector2  # where it was, copied before destruction
    source: Optional[GameObject]  # who dealt the final damage


DestroyedListener = Callable[[Destroyed], None]


class DestructibleComponent(Component):
    """The rule "no health left -> the object is destroyed", kept out of HealthComponent.

    HealthComponent only counts hit points. This component listens to it
    and, when health is depleted, destroys the owner through the normal
    lifecycle: physics drops it, the scene removes it, its engine loop
    stops. Then it reports ``Destroyed``, so effects (explosion, smoke,
    sound) appear as *separate* objects that outlive the destroyed tank.
    Future round management can subscribe to the same event.

    An object that should survive at zero health (a training dummy) simply
    does not get this component.
    """

    def __init__(self, health: HealthComponent, on_destroyed: Optional[DestroyedListener] = None) -> None:
        super().__init__()
        self._health = health
        self._on_destroyed = on_destroyed

    def on_attach(self) -> None:
        self._health.subscribe(self._on_health_changed)

    def on_destroy(self) -> None:
        self._health.unsubscribe(self._on_health_changed)

    def _on_health_changed(self, change: HealthChanged) -> None:
        owner = self.game_object
        if not change.is_depleted or owner.is_destroyed:
            return
        position = Vector2(owner.transform.position)
        owner.destroy()
        if self._on_destroyed is not None:
            self._on_destroyed(Destroyed(owner, position, change.source))
