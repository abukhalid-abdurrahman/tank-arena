"""Bonus configuration: spawning rules, pickup size and lifetime, and each bonus type's effect.

Units: distances in world pixels, time in seconds.
"""

from dataclasses import dataclass, field
from typing import Mapping, Tuple

from bonuses.bonus_type import BonusType
from physics.collision_layers import CollisionLayer
from resources.asset_catalog import SpriteId
from settings.physics_settings import ColliderSettings
from settings.schema import bounded

MAX_ACTIVE_BONUSES = 16
MAX_SPAWN_ATTEMPTS = 1000
MIN_DURATION = 0.1
MIN_SIZE = 1.0


@dataclass(frozen=True)
class HealthBonusSettings:
    sprite: SpriteId = SpriteId.HEALTH_BONUS
    # Health restored, capped at the tank's maximum. A tank at full health
    # drives over the bonus without using it up.
    amount: float = bounded(40.0, minimum=MIN_SIZE)


@dataclass(frozen=True)
class SpeedBonusSettings:
    sprite: SpriteId = SpriteId.SPEED_BOOST_BONUS
    # Top speeds and accelerations are multiplied by this while the boost lasts.
    multiplier: float = bounded(1.5, minimum=1.0)
    duration: float = bounded(6.0, minimum=MIN_DURATION)


@dataclass(frozen=True)
class ShieldBonusSettings:
    sprite: SpriteId = SpriteId.DEFENSIVE_SHIELD_BONUS
    # No damage is taken while the shield lasts; shells still stop on the tank.
    duration: float = bounded(5.0, minimum=MIN_DURATION)


@dataclass(frozen=True)
class WeaponBonusSettings:
    sprite: SpriteId = SpriteId.WEAPON_UPGRADE_BONUS
    # Rounds added, capped at the weapon's maximum. A full tank leaves it lying.
    ammunition: int = bounded(15, minimum=1)


@dataclass(frozen=True)
class BonusSettings:
    """When and where bonuses appear, how long they stay, and what each type does."""

    enabled: bool = True
    # Spawn timing. The first bonus appears `initial_delay` after the round
    # starts; then one every `spawn_interval` while fewer than `max_active`
    # are lying around. After a bonus is collected or expires, the next one
    # comes no sooner than `respawn_delay`.
    initial_delay: float = bounded(4.0, minimum=0.0)
    spawn_interval: float = bounded(7.0, minimum=MIN_DURATION)
    respawn_delay: float = bounded(5.0, minimum=0.0)
    max_active: int = bounded(2, minimum=1, maximum=MAX_ACTIVE_BONUSES)
    # Random positions tried per spawn; if none is free the spawn is skipped
    # and tried again after `spawn_interval`.
    spawn_attempts: int = bounded(30, minimum=1, maximum=MAX_SPAWN_ATTEMPTS)
    # Minimum distance from the bonus collider to the arena edge, so a bonus
    # never sits where a tank (kept inside the world) cannot reach it.
    edge_margin: float = bounded(40.0, minimum=0.0)
    # Free space required around a new bonus: it never appears under or
    # right next to a tank, a wall or another bonus.
    clearance: float = bounded(40.0, minimum=0.0)
    # How long an uncollected bonus stays in the arena.
    lifetime: float = bounded(12.0, minimum=MIN_DURATION)
    # On-screen size of the pickup sprite.
    size: float = bounded(40.0, minimum=MIN_SIZE)
    # The pickup is a trigger: tanks drive through it, nothing is pushed.
    collider: ColliderSettings = field(
        default_factory=lambda: ColliderSettings(
            width=32.0, height=32.0, layer=CollisionLayer.BONUS, mask=(CollisionLayer.TANK,)
        )
    )
    # Types to choose from, uniformly. List a type twice to make it twice as likely.
    pool: Tuple[BonusType, ...] = bounded(tuple(BonusType), minimum=1)
    health: HealthBonusSettings = field(default_factory=HealthBonusSettings)
    speed: SpeedBonusSettings = field(default_factory=SpeedBonusSettings)
    shield: ShieldBonusSettings = field(default_factory=ShieldBonusSettings)
    weapon: WeaponBonusSettings = field(default_factory=WeaponBonusSettings)

    def sprite(self, bonus_type: BonusType) -> SpriteId:
        sprites: Mapping[BonusType, SpriteId] = {
            BonusType.HEALTH: self.health.sprite,
            BonusType.SPEED: self.speed.sprite,
            BonusType.SHIELD: self.shield.sprite,
            BonusType.WEAPON: self.weapon.sprite,
        }
        return sprites[bonus_type]
