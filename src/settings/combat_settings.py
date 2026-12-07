"""Combat configuration: weapon, ammunition, projectile and combat effects.

Units: distances in world pixels, time in seconds, angles in degrees.
"""

from dataclasses import dataclass, field
from typing import Mapping, Tuple

import strings
from effects.effect_id import EffectId
from physics.collision_layers import CollisionLayer
from resources.asset_catalog import AnimationSheetId, SoundId, SpriteId
from settings.physics_settings import ColliderSettings, OffsetSettings
from settings.schema import bounded

MAX_AMMUNITION_LIMIT = 999
MIN_PROJECTILE_SPEED = 1.0
MIN_LIFETIME = 0.05
MIN_FRAME_DURATION = 0.01
MIN_VISUAL_SIZE = 1.0


@dataclass(frozen=True)
class AmmunitionSettings:
    """A simple finite ammunition supply (no reloading or pickups yet)."""

    maximum: int = bounded(30, minimum=1, maximum=MAX_AMMUNITION_LIMIT)
    initial: int = bounded(30, minimum=0, maximum=MAX_AMMUNITION_LIMIT)

    def __post_init__(self) -> None:
        if self.initial > self.maximum:
            raise ValueError(strings.AMMUNITION_INITIAL_ABOVE_MAXIMUM.format(initial=self.initial, maximum=self.maximum))


@dataclass(frozen=True)
class ProjectileSettings:
    """What a weapon fires."""

    speed: float = bounded(560.0, minimum=MIN_PROJECTILE_SPEED)
    damage: float = bounded(20.0, minimum=0.0)
    # After this many seconds an unspent projectile disappears (range = speed * lifetime).
    lifetime: float = bounded(2.5, minimum=MIN_LIFETIME)
    sprite: SpriteId = SpriteId.SHELL
    # On-screen length of the shell in pixels; the sprite is scaled to it once.
    length: float = bounded(16.0, minimum=MIN_VISUAL_SIZE)
    # Projectiles hit tanks and obstacles, but not other projectiles or the
    # window edge (they fly off screen and expire).
    collider: ColliderSettings = field(
        default_factory=lambda: ColliderSettings(
            width=5.0,
            height=12.0,
            layer=CollisionLayer.PROJECTILE,
            mask=(CollisionLayer.TANK, CollisionLayer.OBSTACLE),
        )
    )


@dataclass(frozen=True)
class WeaponSettings:
    """How a tank's gun fires."""

    # Minimum time between two shots; holding Shoot fires at this rate.
    cooldown: float = bounded(0.45, minimum=0.0)
    # Barrel tip relative to the tank center (x = right, y = toward the rear,
    # so a negative y is in front of the tank).
    muzzle_offset: OffsetSettings = field(default_factory=lambda: OffsetSettings(x=0.0, y=-38.0))
    fire_sound: SoundId = SoundId.TANK_SHOOTING
    ammunition: AmmunitionSettings = field(default_factory=AmmunitionSettings)
    projectile: ProjectileSettings = field(default_factory=ProjectileSettings)


@dataclass(frozen=True)
class EffectSettings:
    """One sprite-sheet animation played once."""

    sheet: AnimationSheetId
    # Seconds each frame is shown; the effect lasts frame count * frame_duration.
    frame_duration: float = bounded(0.05, minimum=MIN_FRAME_DURATION)
    # Size in pixels of the largest frame; the others keep their relative size.
    size: float = bounded(40.0, minimum=MIN_VISUAL_SIZE)
    opacity: float = bounded(1.0, minimum=0.0, maximum=1.0)
    # World-space shift from the spot that triggered the effect (e.g. smoke rising a little).
    offset: OffsetSettings = field(default_factory=OffsetSettings)


@dataclass(frozen=True)
class EffectBurstSettings:
    """What one combat event (an impact, a destroyed tank) looks and sounds like."""

    # Effects are drawn in this order (later ones on top).
    effects: Tuple[EffectId, ...]
    sound: SoundId


@dataclass(frozen=True)
class CombatEffectsSettings:
    """Animated combat effects and how impacts combine them."""

    muzzle_flash: EffectSettings = field(
        default_factory=lambda: EffectSettings(AnimationSheetId.MUZZLE, frame_duration=0.035, size=30.0)
    )
    bullet_impact: EffectSettings = field(
        default_factory=lambda: EffectSettings(AnimationSheetId.BULLET_IMPACT, frame_duration=0.06, size=40.0)
    )
    explosion: EffectSettings = field(
        default_factory=lambda: EffectSettings(AnimationSheetId.EXPLOSION, frame_duration=0.06, size=56.0)
    )
    smoke: EffectSettings = field(
        default_factory=lambda: EffectSettings(
            AnimationSheetId.SMOKE_CLOUD, frame_duration=0.12, size=44.0, opacity=0.75, offset=OffsetSettings(0.0, -6.0)
        )
    )
    # The same sheets drawn bigger and slower for a destroyed tank.
    large_explosion: EffectSettings = field(
        default_factory=lambda: EffectSettings(AnimationSheetId.EXPLOSION, frame_duration=0.09, size=130.0)
    )
    large_smoke: EffectSettings = field(
        default_factory=lambda: EffectSettings(
            AnimationSheetId.SMOKE_CLOUD, frame_duration=0.3, size=100.0, opacity=0.8, offset=OffsetSettings(0.0, -12.0)
        )
    )
    # A hit that damaged its target.
    target_hit: EffectBurstSettings = field(
        default_factory=lambda: EffectBurstSettings(
            effects=(EffectId.SMOKE, EffectId.EXPLOSION, EffectId.BULLET_IMPACT), sound=SoundId.PLAYER_DAMAGE
        )
    )
    # A hit on anything that took no damage: a wall, a crate, a teammate.
    obstacle_hit: EffectBurstSettings = field(
        default_factory=lambda: EffectBurstSettings(
            effects=(EffectId.SMOKE, EffectId.BULLET_IMPACT), sound=SoundId.PROJECTILE_IMPACT
        )
    )
    # A tank whose health ran out.
    tank_destroyed: EffectBurstSettings = field(
        default_factory=lambda: EffectBurstSettings(
            effects=(EffectId.LARGE_SMOKE, EffectId.LARGE_EXPLOSION), sound=SoundId.EXPLOSION
        )
    )
    # A crate or barrel shot to pieces: smaller than a tank's explosion.
    obstacle_destroyed: EffectBurstSettings = field(
        default_factory=lambda: EffectBurstSettings(
            effects=(EffectId.SMOKE, EffectId.EXPLOSION), sound=SoundId.EXPLOSION
        )
    )
    # A bonus picked up by a tank.
    bonus_collected: EffectBurstSettings = field(
        default_factory=lambda: EffectBurstSettings(effects=(EffectId.BULLET_IMPACT,), sound=SoundId.BONUS_PICKUP)
    )

    def effect(self, effect_id: EffectId) -> EffectSettings:
        return self._by_id()[effect_id]

    def _by_id(self) -> Mapping[EffectId, EffectSettings]:
        return {
            EffectId.MUZZLE_FLASH: self.muzzle_flash,
            EffectId.BULLET_IMPACT: self.bullet_impact,
            EffectId.EXPLOSION: self.explosion,
            EffectId.SMOKE: self.smoke,
            EffectId.LARGE_EXPLOSION: self.large_explosion,
            EffectId.LARGE_SMOKE: self.large_smoke,
        }
