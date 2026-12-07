"""The Tank entity."""

import random
from dataclasses import dataclass
from typing import Optional, Tuple

import pygame
from pygame.math import Vector2

from audio.audio_mixer import AudioMixer
from combat.launch import ProjectileLauncher
from components.ammunition_component import AmmunitionComponent
from components.audio_component import AudioComponent
from components.collider_component import ColliderComponent
from components.destructible_component import DestroyedListener, DestructibleComponent
from components.dust_component import DustComponent
from components.engine_sound_component import EngineSoundComponent
from components.health_bar_component import HealthBarComponent
from components.health_component import HealthComponent
from components.muzzle_flash_component import MuzzleFlashComponent
from components.rigid_body_component import RigidBodyComponent
from components.shield_indicator_component import ShieldIndicatorComponent
from components.sprite_component import SpriteComponent
from components.status_effects_component import StatusEffectsComponent
from components.tank_movement_component import TankMovementComponent
from components.team_component import TeamComponent
from components.track_marks_component import TrackMarksComponent
from components.transform_component import VectorLike
from components.weapon_component import WeaponComponent
from components.weapon_sound_component import WeaponSoundComponent
from effects.animation import AnimationClip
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
    muzzle_flash: AnimationClip
    shield_ring: pygame.Surface


class Tank(GameObject):
    """A player's tank, built from components.

    Tank only *declares its composition* and its identity (which player
    owns it). Every behavior lives in a component:

    ==========================  ===============================================
    component                   responsibility
    ==========================  ===============================================
    StatusEffectsComponent      timed bonus effects (speed boost, shield)
    RigidBodyComponent          velocity and mass (makes the tank dynamic)
    ColliderComponent           solid hull footprint for the PhysicsSystem
    TankMovementComponent       player input -> velocity, with inertia
                                (top speed scaled by status effects)
    HealthComponent             hit points; others subscribe to changes
                                (damage scaled by status effects)
    DestructibleComponent       destroys the tank when health runs out
    TeamComponent               which side the tank fights for (its player)
    AmmunitionComponent         finite supply of shells
    WeaponComponent             Shoot input -> projectiles, with cooldown
    TrackMarksComponent         imprints on the ground while travelling
    DustComponent               dust puffs behind the tracks
    SpriteComponent             draws the hull
    MuzzleFlashComponent        flash at the barrel after each shot
    ShieldIndicatorComponent    bubble around the tank while shielded
    HealthBarComponent          remaining health, drawn above the tank
    AudioComponent              owns sound playback and loop lifetime
    EngineSoundComponent        engine/track loudness from motion
    WeaponSoundComponent        firing sound after each shot
    ==========================  ===============================================

    Order matters only for drawing: dust is added before the sprite, so
    the tank is drawn on top of its own dust, and the muzzle flash and
    health bar after it, so they are drawn over the hull.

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
        audio: AudioMixer,
        ground: GroundDecals,
        launcher: ProjectileLauncher,
        on_destroyed: Optional[DestroyedListener] = None,
        rng: Optional[random.Random] = None,
    ) -> None:
        super().__init__(position=position, rotation=direction_degrees, scale=(settings.scale, settings.scale))
        self._player_id = player_id
        movement = settings.movement
        collider = settings.collider
        weapon_settings = settings.weapon
        ammunition = weapon_settings.ammunition

        status = self.add_component(StatusEffectsComponent())
        self.add_component(RigidBodyComponent(settings.mass))
        self.add_component(
            ColliderComponent(
                shape=RectangleShape(collider.width, collider.height),
                layer=collider.layer,
                mask=collider.mask,
                offset=Vector2(collider.offset.x, collider.offset.y),
            )
        )
        self.add_component(TankMovementComponent(player_input, movement, status))
        health = self.add_component(HealthComponent(settings.max_health, status))
        self.add_component(DestructibleComponent(health, on_destroyed))
        self.add_component(TeamComponent(player_id))
        self.add_component(AmmunitionComponent(ammunition.maximum, ammunition.initial))
        weapon = self.add_component(WeaponComponent(player_input, weapon_settings, launcher))
        self.add_component(TrackMarksComponent(ground, visuals.track_stamp, settings.track_marks.spacing))
        self.add_component(DustComponent(visuals.dust_frames, settings.dust, movement.max_forward_speed, rng))
        self.add_component(SpriteComponent(visuals.sprite))
        self.add_component(MuzzleFlashComponent(weapon, visuals.muzzle_flash))
        self.add_component(ShieldIndicatorComponent(status, visuals.shield_ring))
        self.add_component(HealthBarComponent(health, settings.health_bar))
        tank_audio = self.add_component(AudioComponent(audio))
        self.add_component(
            EngineSoundComponent(settings.engine_sound, movement.max_forward_speed, movement.max_angular_velocity)
        )
        self.add_component(WeaponSoundComponent(weapon, tank_audio, weapon_settings.fire_sound))

    @property
    def player_id(self) -> int:
        return self._player_id

    def lock_controls(self) -> None:
        """Stop obeying the player: no more driving or shooting (during a countdown, once the round is decided).

        The tank stays in the battle, visible and solid. Without throttle it
        coasts to a stop, so its engine sound winds down naturally.
        """
        self._set_controls_enabled(False)

    def unlock_controls(self) -> None:
        """Obey the player again: driving and shooting (when a round's fight starts)."""
        self._set_controls_enabled(True)

    def _set_controls_enabled(self, enabled: bool) -> None:
        self.get_component(TankMovementComponent).enabled = enabled
        self.get_component(WeaponComponent).enabled = enabled

    def clear_status_effects(self) -> None:
        """End every bonus effect now, so nothing outlasts the round it was collected in."""
        self.get_component(StatusEffectsComponent).clear()
