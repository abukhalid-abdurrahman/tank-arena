"""The Bonus entity: a pickup lying in the arena."""

from typing import Optional

import pygame
from pygame.math import Vector2

from bonuses.bonus_type import BonusType
from components.bonus_component import BonusCollectedListener, BonusComponent, BonusEffectApplier, BonusState
from components.collider_component import ColliderComponent
from components.sprite_component import SpriteComponent
from components.transform_component import VectorLike
from game_objects.game_object import GameObject, RenderLayer
from physics.shapes import RectangleShape
from settings import BonusSettings


class Bonus(GameObject):
    """A collectible bonus, built from components like the Tank and the Projectile.

    ==========================  =================================================
    component                   responsibility
    ==========================  =================================================
    SpriteComponent             draws the pickup
    ColliderComponent           trigger: detects tanks, never blocks them
    BonusComponent              state (available/collected/expired), world
                                lifetime, collection exactly once
    ==========================  =================================================

    The bonus does not decide when or where it appears (``BonusSpawner``)
    or what it does to a tank (``BonusEffects``). It is drawn on the
    ground-decorations layer, under the tanks.
    """

    default_render_layer = RenderLayer.GROUND_DECORATIONS

    def __init__(
        self,
        bonus_type: BonusType,
        position: VectorLike,
        settings: BonusSettings,
        image: pygame.Surface,
        effects: BonusEffectApplier,
        on_collected: Optional[BonusCollectedListener] = None,
    ) -> None:
        super().__init__(position=position)
        collider = settings.collider
        self.add_component(SpriteComponent(image))
        self.add_component(
            ColliderComponent(
                shape=RectangleShape(collider.width, collider.height),
                layer=collider.layer,
                mask=collider.mask,
                offset=Vector2(collider.offset.x, collider.offset.y),
                is_trigger=True,
            )
        )
        self._bonus = self.add_component(BonusComponent(bonus_type, settings.lifetime, effects, on_collected))

    @property
    def bonus_type(self) -> BonusType:
        return self._bonus.bonus_type

    @property
    def state(self) -> BonusState:
        return self._bonus.state
