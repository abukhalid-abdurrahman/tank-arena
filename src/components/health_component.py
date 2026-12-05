"""Hit points of any object that can be damaged."""

from dataclasses import dataclass
from typing import TYPE_CHECKING, Callable, List, Optional

import strings
from components.component import Component

if TYPE_CHECKING:
    from game_objects.game_object import GameObject


@dataclass(frozen=True)
class HealthChanged:
    """Published whenever health changes."""

    previous: float
    current: float
    maximum: float
    source: Optional["GameObject"]  # who caused it, e.g. the tank whose shell hit

    @property
    def is_depleted(self) -> bool:
        return self.current <= 0


HealthListener = Callable[[HealthChanged], None]


class HealthComponent(Component):
    """Current and maximum health, plus notifications when it changes.

    It knows nothing about projectiles: anything (a shell, a mine, lava)
    damages an object by calling ``take_damage``. Other components react
    by subscribing (Observer pattern), e.g. DestructibleComponent
    destroying a tank whose health ran out. Health
    itself does not destroy its owner. What "zero health" means is a game
    rule decided elsewhere.
    """

    def __init__(self, maximum: float) -> None:
        super().__init__()
        if maximum <= 0:
            raise ValueError(strings.HEALTH_NOT_POSITIVE.format(maximum=maximum))
        self._maximum = maximum
        self._current = maximum
        self._listeners: List[HealthListener] = []

    @property
    def current(self) -> float:
        return self._current

    @property
    def maximum(self) -> float:
        return self._maximum

    @property
    def fraction(self) -> float:
        """Current health as a share of the maximum, from 0.0 (depleted) to 1.0 (full)."""
        return self._current / self._maximum

    @property
    def is_depleted(self) -> bool:
        return self._current <= 0

    def subscribe(self, listener: HealthListener) -> None:
        self._listeners.append(listener)

    def unsubscribe(self, listener: HealthListener) -> None:
        if listener in self._listeners:
            self._listeners.remove(listener)

    def take_damage(self, amount: float, source: Optional["GameObject"] = None) -> float:
        """Lose up to ``amount`` health (never below zero) and return how much was actually lost."""
        if amount < 0:
            raise ValueError(strings.DAMAGE_NEGATIVE.format(amount=amount))
        previous = self._current
        self._current = max(0.0, previous - amount)
        lost = previous - self._current
        if lost > 0:
            event = HealthChanged(previous, self._current, self._maximum, source)
            for listener in tuple(self._listeners):
                listener(event)
        return lost

    def on_destroy(self) -> None:
        self._listeners.clear()
