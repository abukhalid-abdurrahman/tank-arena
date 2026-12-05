"""The contract between a weapon and whatever creates its projectiles."""

from dataclasses import dataclass
from typing import TYPE_CHECKING, Protocol

from pygame.math import Vector2

from settings import ProjectileSettings

if TYPE_CHECKING:
    from game_objects.game_object import GameObject


@dataclass(frozen=True)
class LaunchRequest:
    """Everything needed to create one projectile."""

    position: Vector2
    direction_degrees: float
    owner: "GameObject"
    projectile: ProjectileSettings


class ProjectileLauncher(Protocol):
    """Creates projectiles on behalf of weapons.

    The weapon decides *when* and *from where* to fire. Building the
    projectile and adding it to the world is someone else's job (in the
    game: ``ProjectileFactory``, which the battle wires to its scene). This
    keeps WeaponComponent free of scene and physics knowledge, and tests
    can pass a launcher that only records requests.
    """

    def launch(self, request: LaunchRequest) -> None: ...
