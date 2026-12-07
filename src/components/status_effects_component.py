"""Timed status effects on one object, such as a speed boost or a shield."""

from dataclasses import dataclass
from typing import Dict, Tuple

import strings
from components.component import Component
from math_utils import TIME_EPSILON
from status.status_effect import NEUTRAL_MULTIPLIER, Stat, StatusEffect, StatusEffectId, StatusEffectTimer


@dataclass
class _ActiveEffect:
    effect: StatusEffect
    remaining: float


class StatusEffectsComponent(Component):
    """Holds the active timed effects and answers "how much is this stat scaled right now?".

    The key design choice: **base values are never modified**. A component
    that supports a stat keeps its configured base value and multiplies it
    by ``multiplier(stat)`` every time it needs the effective value:

        effective speed = configured max speed x multiplier(MOVEMENT_SPEED)

    When an effect expires it is simply removed, and the multiplier falls
    back to 1.0 by itself. There is nothing to "undo", so an expired
    effect can never leave a value permanently changed, even if two
    effects overlap or a round ends mid-effect.

    Policy for collecting the same effect again: **refresh**. The effect is
    replaced and its full duration starts over; effects never stack with
    themselves. Different effects (speed and shield) combine by
    multiplication.

    Durations count down in fixed steps, like the rest of the gameplay
    timing, so an effect lasts exactly as long at any frame rate.
    """

    def __init__(self) -> None:
        super().__init__()
        self._active: Dict[StatusEffectId, _ActiveEffect] = {}

    def apply(self, effect: StatusEffect) -> None:
        """Start ``effect``, or restart it from its full duration if it is already active."""
        if effect.duration <= 0:
            raise ValueError(strings.DURATION_NOT_POSITIVE.format(duration=effect.duration))
        self._active[effect.effect_id] = _ActiveEffect(effect, effect.duration)

    def is_active(self, effect_id: StatusEffectId) -> bool:
        return effect_id in self._active

    def remaining(self, effect_id: StatusEffectId) -> float:
        """Seconds left on an effect; 0 if it is not active."""
        active = self._active.get(effect_id)
        return active.remaining if active is not None else 0.0

    def timers(self) -> Tuple[StatusEffectTimer, ...]:
        """Every active effect with its remaining time, oldest first; a snapshot, safe to keep."""
        return tuple(
            StatusEffectTimer(effect_id, active.remaining, active.effect.duration)
            for effect_id, active in self._active.items()
        )

    def multiplier(self, stat: Stat) -> float:
        """Product of every active effect's multiplier for ``stat`` (1.0 when none applies)."""
        result = NEUTRAL_MULTIPLIER
        for active in self._active.values():
            result *= active.effect.multipliers.get(stat, NEUTRAL_MULTIPLIER)
        return result

    def clear(self) -> None:
        """End every effect immediately (e.g. when a round is over)."""
        self._active.clear()

    def fixed_update(self, step: float) -> None:
        for active in self._active.values():
            active.remaining -= step
        self._active = {
            effect_id: active for effect_id, active in self._active.items() if active.remaining > TIME_EPSILON
        }

    def on_destroy(self) -> None:
        self.clear()
