"""Creates bonuses during the battle and hands them to the world (Factory pattern)."""

from typing import Callable, Dict, Optional

import pygame
from pygame.math import Vector2

from bonuses.bonus import Bonus
from bonuses.bonus_type import BonusType
from components.bonus_component import BonusCollectedListener, BonusEffectApplier
from game_objects.game_object import GameObject
from resources.asset_catalog import SpriteId
from resources.resource_manager import OPAQUE_ALPHA_THRESHOLD, ResourceManager
from settings import BonusSettings

SpawnFunction = Callable[[GameObject], GameObject]


class BonusFactory:
    """Builds a fully composed Bonus and registers it through the scene's ``spawn``.

    Like ``ProjectileFactory``, this is the runtime-creation path for one
    kind of object: construct with configuration, attach components, place
    it, then ``spawn`` adds it to the scene's objects (update and render)
    and, because it has a collider, to the PhysicsSystem. Nothing else
    touches the scene's collections, so a bonus can never exist in one
    system but not the other.

    A generic ``ObjectFactory`` was considered and not added: the scene's
    ``spawn`` already is the single registration point, and each factory
    only knows how to build its own kind of object.

    Each bonus sprite is cropped and scaled once, then shared by every
    bonus of that type.
    """

    def __init__(
        self,
        settings: BonusSettings,
        resources: ResourceManager,
        effects: BonusEffectApplier,
        spawn: SpawnFunction,
        on_collected: Optional[BonusCollectedListener] = None,
    ) -> None:
        self._settings = settings
        self._resources = resources
        self._effects = effects
        self._spawn = spawn
        self._on_collected = on_collected
        self._images: Dict[SpriteId, pygame.Surface] = {}

    def create(self, bonus_type: BonusType, position: Vector2) -> Bonus:
        bonus = Bonus(
            bonus_type, position, self._settings, self._image(bonus_type), self._effects, self._on_collected
        )
        self._spawn(bonus)
        return bonus

    def _image(self, bonus_type: BonusType) -> pygame.Surface:
        sprite = self._settings.sprite(bonus_type)
        if sprite not in self._images:
            self._images[sprite] = _fit_to_size(self._resources.get_image(sprite), self._settings.size)
        return self._images[sprite]


def _fit_to_size(sprite: pygame.Surface, size: float) -> pygame.Surface:
    """Crop to the visible pixels and scale so the longer side is ``size``, keeping proportions."""
    visible = sprite.subsurface(sprite.get_bounding_rect(OPAQUE_ALPHA_THRESHOLD))
    factor = size / max(visible.get_width(), visible.get_height())
    scaled = (max(1, round(visible.get_width() * factor)), max(1, round(visible.get_height() * factor)))
    return pygame.transform.smoothscale(visible, scaled)
