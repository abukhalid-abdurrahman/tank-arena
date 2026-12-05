"""The event a projectile reports when it hits something."""

from dataclasses import dataclass
from enum import Enum, auto
from typing import TYPE_CHECKING

from pygame.math import Vector2

if TYPE_CHECKING:
    from game_objects.game_object import GameObject


class ImpactKind(Enum):
    TARGET = auto()  # the hit damaged what it struck
    OBSTACLE = auto()  # it struck something that took no damage (a wall, a teammate)


@dataclass(frozen=True)
class ProjectileImpact:
    position: Vector2
    kind: ImpactKind
    target: "GameObject"
    damage_dealt: float
