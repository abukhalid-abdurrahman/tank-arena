"""Creates projectiles for weapons and hands them to the world (Factory pattern)."""

from typing import Callable, Dict, Optional, Tuple

import pygame

from combat.launch import LaunchRequest
from components.projectile_component import ImpactListener
from game_objects.game_object import GameObject
from game_objects.projectile import Projectile
from resources.asset_catalog import SpriteId
from resources.resource_manager import OPAQUE_ALPHA_THRESHOLD, ResourceManager

SpawnFunction = Callable[[GameObject], None]
ImageKey = Tuple[SpriteId, float]


class ProjectileFactory:
    """The game's ProjectileLauncher: builds a Projectile per launch request and spawns it.

    ``spawn`` is supplied by the owner of the world (the battle scene). It
    registers the new object with the scene's objects and the physics
    system, so neither weapons nor this factory know about scenes.

    The shell sprite is scaled to its on-screen length once per sprite and
    length, then shared by every projectile. A projectile only rotates its
    shared image once when it is first drawn.
    """

    def __init__(
        self,
        resources: ResourceManager,
        spawn: SpawnFunction,
        on_impact: Optional[ImpactListener] = None,
    ) -> None:
        self._resources = resources
        self._spawn = spawn
        self._on_impact = on_impact
        self._images: Dict[ImageKey, pygame.Surface] = {}

    def launch(self, request: LaunchRequest) -> None:
        settings = request.projectile
        projectile = Projectile(
            position=request.position,
            direction_degrees=request.direction_degrees,
            settings=settings,
            image=self._image(settings.sprite, settings.length),
            owner=request.owner,
            on_impact=self._on_impact,
        )
        self._spawn(projectile)

    def _image(self, sprite: SpriteId, length: float) -> pygame.Surface:
        key = (sprite, length)
        if key not in self._images:
            self._images[key] = _scaled_to_length(self._resources.get_image(sprite), length)
        return self._images[key]


def _scaled_to_length(sprite: pygame.Surface, length: float) -> pygame.Surface:
    """Crop the sprite to its visible pixels and scale it so its height (nose to tail) is ``length``."""
    visible = sprite.subsurface(sprite.get_bounding_rect(OPAQUE_ALPHA_THRESHOLD))
    factor = length / visible.get_height()
    size = (max(1, round(visible.get_width() * factor)), max(1, round(length)))
    return pygame.transform.smoothscale(visible, size)
