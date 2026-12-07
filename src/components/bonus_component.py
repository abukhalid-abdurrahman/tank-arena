"""The life of one bonus pickup: available, then collected or expired."""

from dataclasses import dataclass
from enum import Enum, auto
from typing import Callable, Optional, Protocol

from pygame.math import Vector2

import strings
from bonuses.bonus_type import BonusType
from components.component import Component
from game_objects.game_object import GameObject
from math_utils import TIME_EPSILON
from physics.collision_event import CollisionEvent


class BonusState(Enum):
    """One explicit state instead of ``is_collected`` / ``is_expired`` flags."""

    AVAILABLE = auto()  # lying in the arena, can be collected
    COLLECTED = auto()  # a tank took it; final
    EXPIRED = auto()  # nobody took it in time; final


@dataclass(frozen=True)
class BonusCollected:
    """Published once, when a bonus is collected (Observer pattern)."""

    bonus_type: BonusType
    position: Vector2  # where the bonus was, copied before it was removed
    collector: GameObject


BonusCollectedListener = Callable[[BonusCollected], None]


class BonusEffectApplier(Protocol):
    """Decides whether a collector may take a bonus and applies it (``BonusEffects``)."""

    def apply(self, bonus_type: BonusType, collector: GameObject) -> bool: ...


class BonusComponent(Component):
    """Turns "a tank overlaps the pickup" into "the bonus is collected, exactly once".

    The PhysicsSystem reports overlaps with the bonus's trigger collider
    (nothing is pushed). While AVAILABLE, each overlap asks the injected
    rules whether the overlapping object may use the bonus. The first
    yes moves the bonus to COLLECTED and destroys its GameObject, which
    takes it out of physics and rendering. Any later report (the second
    tank in the same step, the next physics step) finds the bonus no longer
    AVAILABLE and is ignored, so there is no duplicate collection.

    Physics keeps reporting an overlap every step while it lasts, so a tank
    that could not use the bonus on arrival (full health) collects it the
    moment it can (after taking a hit), without driving off and back.

    The world lifetime is counted here in fixed steps. It is a different
    clock from the duration of the effect a collected bonus gives a tank:
    that one lives in the tank's StatusEffectsComponent.
    """

    def __init__(
        self,
        bonus_type: BonusType,
        lifetime: float,
        effects: BonusEffectApplier,
        on_collected: Optional[BonusCollectedListener] = None,
    ) -> None:
        super().__init__()
        if lifetime < 0:
            raise ValueError(strings.DURATION_NEGATIVE.format(duration=lifetime))
        self._bonus_type = bonus_type
        self._lifetime = lifetime
        self._effects = effects
        self._on_collected = on_collected
        self._age = 0.0
        self._state = BonusState.AVAILABLE

    @property
    def bonus_type(self) -> BonusType:
        return self._bonus_type

    @property
    def state(self) -> BonusState:
        return self._state

    @property
    def remaining_lifetime(self) -> float:
        return max(0.0, self._lifetime - self._age)

    def fixed_update(self, step: float) -> None:
        if self._state is not BonusState.AVAILABLE:
            return
        self._age += step
        if self._age >= self._lifetime - TIME_EPSILON:
            self._finish(BonusState.EXPIRED)

    def on_collision(self, collision: CollisionEvent) -> None:
        if self._state is not BonusState.AVAILABLE:
            return
        if not self._effects.apply(self._bonus_type, collision.other):
            return
        position = Vector2(self.game_object.transform.position)
        self._finish(BonusState.COLLECTED)
        if self._on_collected is not None:
            self._on_collected(BonusCollected(self._bonus_type, position, collision.other))

    def _finish(self, state: BonusState) -> None:
        self._state = state
        self.game_object.destroy()
