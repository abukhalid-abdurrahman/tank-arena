"""The Projectile entity: a shell in flight."""

from typing import Optional

import pygame
from pygame.math import Vector2

from components.collider_component import ColliderComponent
from components.lifetime_component import LifetimeComponent
from components.projectile_component import ImpactListener, ProjectileComponent
from components.rigid_body_component import RigidBodyComponent
from components.sprite_component import SpriteComponent
from components.transform_component import VectorLike
from game_objects.game_object import GameObject
from physics.shapes import RectangleShape
from settings import ProjectileSettings

# Projectile colliders are triggers, so mass never enters a collision
# response. The rigid body only needs *a* valid mass to be dynamic.
PROJECTILE_MASS = 1.0


class Projectile(GameObject):
    """A generic physical projectile, built from components like the Tank.

    ==========================  =================================================
    component                   responsibility
    ==========================  =================================================
    RigidBodyComponent          constant velocity; the PhysicsSystem moves it
    ColliderComponent           trigger collider: reports hits, pushes nothing
    ProjectileComponent         owner, damage, what happens on a hit
    LifetimeComponent           removal after the configured lifetime
    SpriteComponent             draws the shell, rotated to its direction
    ==========================  =================================================

    There is no movement code here. The velocity is set once and the
    PhysicsSystem integrates it in fixed steps, exactly as it moves tanks.
    Nothing changes the velocity afterwards (no drag, no homing), so the
    direction stays constant.
    """

    def __init__(
        self,
        position: VectorLike,
        direction_degrees: float,
        settings: ProjectileSettings,
        image: pygame.Surface,
        owner: GameObject,
        on_impact: Optional[ImpactListener] = None,
    ) -> None:
        super().__init__(position=position, rotation=direction_degrees)
        collider = settings.collider

        body = self.add_component(RigidBodyComponent(PROJECTILE_MASS))
        body.velocity = Vector2(0, -1).rotate(direction_degrees) * settings.speed
        self.add_component(
            ColliderComponent(
                shape=RectangleShape(collider.width, collider.height),
                layer=collider.layer,
                mask=collider.mask,
                offset=Vector2(collider.offset.x, collider.offset.y),
                is_trigger=True,
            )
        )
        self.add_component(ProjectileComponent(owner, settings.damage, on_impact))
        self.add_component(LifetimeComponent(settings.lifetime))
        self.add_component(SpriteComponent(image))

    @property
    def owner(self) -> GameObject:
        return self.get_component(ProjectileComponent).owner
