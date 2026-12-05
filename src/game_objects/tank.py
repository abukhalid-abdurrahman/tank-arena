"""The Tank entity."""

import random
from dataclasses import dataclass
from typing import Optional, Tuple

import pygame
from pygame.math import Vector2

from components.audio_component import AudioComponent, SoundSource
from components.collider_component import ColliderComponent
from components.dust_component import DustComponent
from components.engine_sound_component import EngineSoundComponent
from components.rigid_body_component import RigidBodyComponent
from components.sprite_component import SpriteComponent
from components.tank_movement_component import TankMovementComponent
from components.track_marks_component import TrackMarksComponent
from components.transform_component import VectorLike
from effects.ground_decals import GroundDecals
from game_objects.game_object import GameObject
from input_system.player_input import PlayerInput
from physics.shapes import RectangleShape
from settings import TankSettings


@dataclass(frozen=True)
class TankVisuals:
    """Images a tank is drawn with; prepared once per battle and shared between tanks."""

    sprite: pygame.Surface
    track_stamp: pygame.Surface
    dust_frames: Tuple[pygame.Surface, ...]


class Tank(GameObject):
    """A player's tank, built from components.

    Tank only *declares its composition* and its identity (which player
    owns it). Every behavior lives in a component:

    ==========================  ===============================================
    component                   responsibility
    ==========================  ===============================================
    RigidBodyComponent          velocity and mass (makes the tank dynamic)
    ColliderComponent           solid hull footprint for the PhysicsSystem
    TankMovementComponent       player input -> velocity, with inertia
    TrackMarksComponent         imprints on the ground while travelling
    DustComponent               dust puffs behind the tracks
    SpriteComponent             draws the hull
    AudioComponent              owns sound playback and loop lifetime
    EngineSoundComponent        engine/track loudness from motion
    ==========================  ===============================================

    Order matters only for drawing: dust is added before the sprite, so
    the tank is drawn on top of its own dust.

    Nothing here refers to a specific player. Player 1 and Player 2
    differ only in the values passed in, which come from configuration.
    """

    def __init__(
        self,
        player_id: int,
        position: VectorLike,
        direction_degrees: float,
        settings: TankSettings,
        visuals: TankVisuals,
        player_input: PlayerInput,
        sound_source: SoundSource,
        ground: GroundDecals,
        rng: Optional[random.Random] = None,
    ) -> None:
        super().__init__(position=position, rotation=direction_degrees, scale=(settings.scale, settings.scale))
        self._player_id = player_id
        movement = settings.movement
        collider = settings.collider

        self.add_component(RigidBodyComponent(settings.mass))
        self.add_component(
            ColliderComponent(
                shape=RectangleShape(collider.width, collider.height),
                layer=collider.layer,
                mask=collider.mask,
                offset=Vector2(collider.offset.x, collider.offset.y),
            )
        )
        self.add_component(TankMovementComponent(player_input, movement))
        self.add_component(TrackMarksComponent(ground, visuals.track_stamp, settings.track_marks.spacing))
        self.add_component(DustComponent(visuals.dust_frames, settings.dust, movement.max_forward_speed, rng))
        self.add_component(SpriteComponent(visuals.sprite))
        self.add_component(AudioComponent(sound_source))
        self.add_component(
            EngineSoundComponent(settings.engine_sound, movement.max_forward_speed, movement.max_angular_velocity)
        )

    @property
    def player_id(self) -> int:
        return self._player_id
