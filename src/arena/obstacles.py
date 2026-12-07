"""Obstacles: crates, oil barrels and rocks placed by the level."""

from typing import Callable, Dict, Optional

import pygame
from pygame.math import Vector2

from arena.obstacle_kind import ColliderKind, ObstacleKind
from components.collider_component import ColliderComponent
from components.destructible_component import DestroyedListener, DestructibleComponent
from components.health_component import HealthComponent
from components.sprite_component import SpriteComponent
from components.transform_component import VectorLike
from game_objects.game_object import GameObject
from physics.shapes import CollisionShape, MaskShape, RectangleShape
from resources.asset_catalog import SpriteId
from settings.arena_settings import ArenaSettings, ObstacleSettings

ImageSource = Callable[[SpriteId], pygame.Surface]

# Pixels at or below this alpha are padding when the sprite is trimmed
# (same rule the ResourceManager uses for animation frames).
TRIM_ALPHA_THRESHOLD = 20


class Obstacle(GameObject):
    """A static piece of scenery that blocks tanks and stops shells.

    ==========================  =================================================
    component                   responsibility
    ==========================  =================================================
    SpriteComponent             draws it
    ColliderComponent           static footprint: a box or the sprite's pixels
    HealthComponent             (destructible kinds only) hit points
    DestructibleComponent       (destructible kinds only) removes it at zero
    ==========================  =================================================

    There is no RigidBodyComponent, which is what makes it static: the
    PhysicsSystem pushes tanks out of it but never moves it.

    Destructible obstacles need no combat code of their own. A shell damages
    anything that has health and belongs to no team (``combat.targeting``),
    and DestructibleComponent destroys it through the same lifecycle as a
    tank, so physics, rendering and effects all treat it the same way.
    """

    def __init__(
        self,
        kind: ObstacleKind,
        position: VectorLike,
        settings: ObstacleSettings,
        image: pygame.Surface,
        shape: CollisionShape,
        on_destroyed: Optional[DestroyedListener] = None,
    ) -> None:
        super().__init__(position=position)
        self._kind = kind
        collider = settings.collider
        self.add_component(SpriteComponent(image))
        self.add_component(
            ColliderComponent(
                shape=shape,
                layer=collider.layer,
                mask=collider.mask,
                offset=Vector2(collider.offset.x, collider.offset.y),
            )
        )
        if settings.destructible:
            health = self.add_component(HealthComponent(settings.max_health))
            self.add_component(DestructibleComponent(health, on_destroyed))

    @property
    def kind(self) -> ObstacleKind:
        return self._kind


class ObstacleFactory:
    """Creates obstacles, preparing each kind's image and collision shape once (Factory pattern).

    Trimming and scaling a 256 px sprite, and reading a pixel mask from it,
    are done once per kind in the constructor. Every crate then shares one
    Surface, and every rock pile shares one MaskShape (with its cache of
    rotated masks), however many the level places.
    """

    def __init__(
        self,
        settings: ArenaSettings,
        images: ImageSource,
        on_destroyed: Optional[DestroyedListener] = None,
    ) -> None:
        self._settings = settings
        self._on_destroyed = on_destroyed
        self._images: Dict[ObstacleKind, pygame.Surface] = {
            kind: _trimmed_to_size(images(settings.obstacle(kind).sprite), settings.obstacle(kind).size)
            for kind in ObstacleKind
        }
        self._shapes: Dict[ObstacleKind, CollisionShape] = {
            kind: self._shape_for(settings.obstacle(kind), self._images[kind]) for kind in ObstacleKind
        }

    def image(self, kind: ObstacleKind) -> pygame.Surface:
        return self._images[kind]

    def shape(self, kind: ObstacleKind) -> CollisionShape:
        return self._shapes[kind]

    def create(self, kind: ObstacleKind, position: Vector2) -> Obstacle:
        return Obstacle(
            kind,
            position,
            self._settings.obstacle(kind),
            self._images[kind],
            self._shapes[kind],
            self._on_destroyed,
        )

    def _shape_for(self, settings: ObstacleSettings, image: pygame.Surface) -> CollisionShape:
        if settings.collider_kind is ColliderKind.PIXEL_MASK:
            # Read from the image *as drawn*, so the footprint matches the visible pixels.
            return MaskShape.from_surface(image, self._settings.pixel_mask_alpha_threshold)
        return RectangleShape(settings.collider.width, settings.collider.height)


def _trimmed_to_size(image: pygame.Surface, size: float) -> pygame.Surface:
    """Crop transparent padding, then scale so the longest side is ``size`` (aspect ratio kept)."""
    visible = image.subsurface(image.get_bounding_rect(TRIM_ALPHA_THRESHOLD))
    width, height = visible.get_size()
    factor = size / max(width, height)
    return pygame.transform.smoothscale(visible, (max(1, round(width * factor)), max(1, round(height * factor))))
