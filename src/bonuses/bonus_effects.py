"""What each bonus does to the tank that collects it."""

from typing import Callable, Mapping, Optional, Type, TypeVar

from bonuses.bonus_type import BonusType
from components.ammunition_component import AmmunitionComponent
from components.component import Component
from components.health_component import HealthComponent
from components.status_effects_component import StatusEffectsComponent
from game_objects.game_object import GameObject
from settings import BonusSettings
from status.status_effect import Stat, StatusEffect, StatusEffectId

# A shield scales incoming damage to nothing.
SHIELD_DAMAGE_MULTIPLIER = 0.0

ComponentType = TypeVar("ComponentType", bound=Component)
BonusRule = Callable[[GameObject], bool]


class BonusEffects:
    """The collection rules: who may collect a bonus, and what it changes.

    Each bonus works through the public interface of the component it
    affects, never through Tank fields:

    ======  ======================================  ===========================
    bonus   effect                                  used up when
    ======  ======================================  ===========================
    HEALTH  ``HealthComponent.heal``                health was restored
    SPEED   timed ``MOVEMENT_SPEED`` multiplier     always (refreshes duration)
    SHIELD  timed ``DAMAGE_TAKEN`` multiplier of 0  always (refreshes duration)
    WEAPON  ``AmmunitionComponent.refill``          ammunition was added
    ======  ======================================  ===========================

    ``apply`` returns whether the bonus was used up. A tank at full health
    (or full ammunition) drives over that bonus and leaves it for later,
    instead of wasting it.

    Eligibility: the collector must be active and able to carry status
    effects (``StatusEffectsComponent``). Tanks are; shells, walls and
    effects are not. The rule is a capability, not ``isinstance(Tank)``,
    so a future AI vehicle with the same components qualifies too.
    """

    def __init__(self, settings: BonusSettings) -> None:
        self._settings = settings
        self._rules: Mapping[BonusType, BonusRule] = {
            BonusType.HEALTH: self._restore_health,
            BonusType.SPEED: self._boost_speed,
            BonusType.SHIELD: self._raise_shield,
            BonusType.WEAPON: self._refill_ammunition,
        }

    def apply(self, bonus_type: BonusType, collector: GameObject) -> bool:
        """Apply ``bonus_type`` to ``collector``; return True if the bonus was used up."""
        if not collector.is_active or _find(collector, StatusEffectsComponent) is None:
            return False
        return self._rules[bonus_type](collector)

    def _restore_health(self, collector: GameObject) -> bool:
        health = _find(collector, HealthComponent)
        return health is not None and health.heal(self._settings.health.amount) > 0

    def _boost_speed(self, collector: GameObject) -> bool:
        speed = self._settings.speed
        boost = StatusEffect(StatusEffectId.SPEED_BOOST, speed.duration, {Stat.MOVEMENT_SPEED: speed.multiplier})
        collector.get_component(StatusEffectsComponent).apply(boost)
        return True

    def _raise_shield(self, collector: GameObject) -> bool:
        shield = StatusEffect(
            StatusEffectId.SHIELD, self._settings.shield.duration, {Stat.DAMAGE_TAKEN: SHIELD_DAMAGE_MULTIPLIER}
        )
        collector.get_component(StatusEffectsComponent).apply(shield)
        return True

    def _refill_ammunition(self, collector: GameObject) -> bool:
        ammunition = _find(collector, AmmunitionComponent)
        return ammunition is not None and ammunition.refill(self._settings.weapon.ammunition) > 0


def _find(game_object: GameObject, component_type: Type[ComponentType]) -> Optional[ComponentType]:
    return game_object.get_component(component_type) if game_object.has_component(component_type) else None
