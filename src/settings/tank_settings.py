"""Tank configuration: movement feel, physical body, health and its bar, weapon and movement effects.

Units: distances in world pixels, time in seconds, angles in degrees.
"""

from dataclasses import dataclass, field

from physics.collision_layers import CollisionLayer
from resources.asset_catalog import SoundId
from settings.combat_settings import WeaponSettings
from settings.physics_settings import ColliderSettings, OffsetSettings
from settings.schema import bounded

# Sprite scale limits: below this a tank is invisible; above, it fills the arena.
MIN_SPRITE_SCALE = 0.05
MAX_SPRITE_SCALE = 4.0
MIN_RATE = 1.0
MIN_MASS = 0.01
MAX_PARTICLES_LIMIT = 1000
MIN_HEALTH = 1.0


@dataclass(frozen=True)
class TankMovementSettings:
    """Speeds and how quickly they change; together they define the tank's "weight"."""

    # Linear movement (px/s and px/s^2).
    forward_acceleration: float = bounded(240.0, minimum=MIN_RATE)
    reverse_acceleration: float = bounded(170.0, minimum=MIN_RATE)
    max_forward_speed: float = bounded(190.0, minimum=MIN_RATE)
    max_reverse_speed: float = bounded(110.0, minimum=MIN_RATE)
    # Used while input points against the current motion (e.g. "back" while
    # rolling forward). Stronger than acceleration, so changing direction
    # feels responsive.
    brake_deceleration: float = bounded(520.0, minimum=MIN_RATE)
    # Rolling resistance when there is no movement input: the tank coasts to a stop.
    coast_deceleration: float = bounded(300.0, minimum=MIN_RATE)

    # Rotation (deg/s and deg/s^2).
    angular_acceleration: float = bounded(320.0, minimum=MIN_RATE)
    max_angular_velocity: float = bounded(110.0, minimum=MIN_RATE)
    # Angular damping: how fast turning slows down when released or reversed.
    angular_deceleration: float = bounded(480.0, minimum=MIN_RATE)


@dataclass(frozen=True)
class TrackMarkSettings:
    """Track imprints left on the ground."""

    # A new imprint every `spacing` pixels travelled; imprints are as long as
    # the spacing, so they join into a continuous trail.
    spacing: float = bounded(10.0, minimum=MIN_RATE)
    width: float = bounded(52.0, minimum=MIN_RATE)
    opacity: float = bounded(0.35, minimum=0.0, maximum=1.0)


@dataclass(frozen=True)
class DustSettings:
    """Dust kicked up by the tracks."""

    max_particles: int = bounded(96, minimum=1, maximum=MAX_PARTICLES_LIMIT)
    # Particles per second at full speed; scales down linearly with speed.
    emission_rate: float = bounded(36.0, minimum=0.0)
    # Below this speed no dust is produced.
    min_speed: float = bounded(20.0, minimum=0.0)
    lifetime: float = bounded(0.9, minimum=0.05)
    # Largest puff size in pixels (the sprite sheet frames grow up to it).
    size: float = bounded(30.0, minimum=MIN_RATE)
    opacity: float = bounded(0.55, minimum=0.0, maximum=1.0)
    # Random drift speed of a puff, in px/s.
    drift_speed: float = bounded(14.0, minimum=0.0)
    # Where the dust appears: the rear of each track, relative to the tank center.
    track_offset: OffsetSettings = field(default_factory=lambda: OffsetSettings(x=20.0, y=30.0))


@dataclass(frozen=True)
class EngineSoundSettings:
    """Engine and track loops whose volume follows how hard the tank is working."""

    engine_sound: SoundId = SoundId.TANK_ENGINE
    tracks_sound: SoundId = SoundId.TANK_MOVEMENT
    idle_volume: float = bounded(0.12, minimum=0.0, maximum=1.0)
    max_volume: float = bounded(0.45, minimum=0.0, maximum=1.0)
    tracks_max_volume: float = bounded(0.35, minimum=0.0, maximum=1.0)
    # Volume change per second; smooths out abrupt jumps when input changes.
    volume_change_rate: float = bounded(1.5, minimum=0.01)


@dataclass(frozen=True)
class HealthBarSettings:
    """The health indicator drawn above each tank (screen pixels, not scaled with the tank)."""

    width: float = bounded(56.0, minimum=MIN_RATE)
    height: float = bounded(7.0, minimum=MIN_RATE)
    # Distance from the tank's center up to the bar's center. Measured straight
    # up the screen, so the bar stays above the tank whichever way it faces.
    offset: float = bounded(48.0, minimum=0.0)
    border: int = bounded(1, minimum=0)
    # At or below this share of maximum health the bar turns to its warning color.
    low_health_fraction: float = bounded(0.3, minimum=0.0, maximum=1.0)


@dataclass(frozen=True)
class TankSettings:
    """Parameters shared by every tank, whoever controls it."""

    # Uniform scale applied to the tank sprite (the source art is 256x256 px).
    scale: float = bounded(0.35, minimum=MIN_SPRITE_SCALE, maximum=MAX_SPRITE_SCALE)
    # Relative mass: in tank-vs-tank collisions the lighter tank is pushed more.
    mass: float = bounded(1.0, minimum=MIN_MASS)
    # The hull footprint, excluding the barrel and transparent sprite padding.
    collider: ColliderSettings = field(
        default_factory=lambda: ColliderSettings(
            width=56.0,
            height=66.0,
            offset=OffsetSettings(x=0.0, y=2.0),
            mask=(
                CollisionLayer.TANK,
                CollisionLayer.OBSTACLE,
                CollisionLayer.BOUNDARY,
                CollisionLayer.PROJECTILE,
                CollisionLayer.BONUS,
            ),
        )
    )
    max_health: float = bounded(100.0, minimum=MIN_HEALTH)
    health_bar: HealthBarSettings = field(default_factory=HealthBarSettings)
    # Radius of the ring drawn around the tank while a shield bonus protects it.
    shield_indicator_radius: float = bounded(46.0, minimum=MIN_RATE)
    weapon: WeaponSettings = field(default_factory=WeaponSettings)
    movement: TankMovementSettings = field(default_factory=TankMovementSettings)
    track_marks: TrackMarkSettings = field(default_factory=TrackMarkSettings)
    dust: DustSettings = field(default_factory=DustSettings)
    engine_sound: EngineSoundSettings = field(default_factory=EngineSoundSettings)
