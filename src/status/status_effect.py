"""What a status effect is: which stats it scales, by how much, and for how long."""

from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Mapping, Protocol


class Stat(Enum):
    """Gameplay values that status effects may scale.

    Only stats something in the game actually changes are listed. A new
    one is added together with the component that reads it.
    """

    MOVEMENT_SPEED = auto()  # read by TankMovementComponent (top speeds and acceleration)
    DAMAGE_TAKEN = auto()  # read by HealthComponent (0 = invulnerable)


class StatusEffectId(Enum):
    """Identity of an effect. Applying an effect that is already active refreshes it."""

    SPEED_BOOST = auto()
    SHIELD = auto()


NEUTRAL_MULTIPLIER = 1.0


@dataclass(frozen=True)
class StatusEffect:
    """A timed set of stat multipliers, e.g. "movement speed x1.5 for 6 seconds"."""

    effect_id: StatusEffectId
    duration: float
    multipliers: Mapping[Stat, float] = field(default_factory=dict)


@dataclass(frozen=True)
class StatusEffectTimer:
    """A read-only snapshot of one active effect: which one, and how long it still lasts.

    Handed out to presentation (the HUD) instead of the component's own
    bookkeeping, so a reader can show the effect but never extend, shorten
    or remove it.
    """

    effect_id: StatusEffectId
    remaining: float
    duration: float

    @property
    def fraction_left(self) -> float:
        """Share of the duration still to run, from 1.0 (just collected) to 0.0 (expiring)."""
        return self.remaining / self.duration


class StatSource(Protocol):
    """Anything that can tell a component how much a stat is currently scaled.

    Components depend on this small interface, not on the status-effect
    machinery behind it, so they stay usable (and testable) without it.
    """

    def multiplier(self, stat: Stat) -> float: ...
