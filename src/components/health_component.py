"""Hit points of any object that can be damaged."""

from dataclasses import dataclass
from typing import TYPE_CHECKING, Callable, List, Optional

import strings
from components.component import Component
from status.status_effect import Stat, StatSource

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

    Incoming damage is scaled by the optional ``stats`` source
    (``Stat.DAMAGE_TAKEN``): a shield sets it to 0. Health only asks for the
    multiplier, so it knows nothing about shields or bonuses.

    ``heal`` restores health up to the maximum but never revives: a
    depleted object stays depleted.
    """

    def __init__(self, maximum: float, stats: Optional[StatSource] = None) -> None:
        super().__init__()
        if maximum <= 0:
            raise ValueError(strings.HEALTH_NOT_POSITIVE.format(maximum=maximum))
        self._maximum = maximum
        self._current = maximum
        self._stats = stats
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
        """Lose up to ``amount`` health (scaled by DAMAGE_TAKEN, never below zero); return what was lost."""
        if amount < 0:
            raise ValueError(strings.DAMAGE_NEGATIVE.format(amount=amount))
        scale = self._stats.multiplier(Stat.DAMAGE_TAKEN) if self._stats is not None else 1.0
        return -self._change_to(max(0.0, self._current - amount * scale), source)

    def heal(self, amount: float, source: Optional["GameObject"] = None) -> float:
        """Restore up to ``amount`` health (never above the maximum, never from zero); return what was restored."""
        if amount < 0:
            raise ValueError(strings.HEAL_NEGATIVE.format(amount=amount))
        if self.is_depleted:
            return 0.0
        return self._change_to(min(self._maximum, self._current + amount), source)

    def _change_to(self, new_value: float, source: Optional["GameObject"]) -> float:
        """Set health, notify listeners if it changed, and return the signed change."""
        previous = self._current
        self._current = new_value
        if new_value != previous:
            event = HealthChanged(previous, new_value, self._maximum, source)
            for listener in tuple(self._listeners):
                listener(event)
        return new_value - previous

    def on_destroy(self) -> None:
        self._listeners.clear()
