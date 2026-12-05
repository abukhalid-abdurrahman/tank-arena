"""Physics configuration: simulation rate and generic collider description."""

from dataclasses import dataclass, field
from typing import Tuple

from physics.collision_layers import CollisionLayer
from settings.schema import bounded

MIN_PHYSICS_RATE_HZ = 30
MAX_PHYSICS_RATE_HZ = 480
MAX_SUBSTEPS_LIMIT = 32
MAX_SOLVER_ITERATIONS = 16
MIN_COLLIDER_SIZE = 1.0


@dataclass(frozen=True)
class PhysicsSettings:
    """How the physics simulation advances."""

    # Physics runs in fixed steps of 1 / update_rate_hz seconds, regardless
    # of the frame rate, so movement and collisions are reproducible.
    update_rate_hz: int = bounded(120, minimum=MIN_PHYSICS_RATE_HZ, maximum=MAX_PHYSICS_RATE_HZ)
    # Safety cap on steps per frame. After a long stall (window dragged,
    # breakpoint) the simulation skips ahead instead of trying to catch up
    # forever (the "spiral of death").
    max_substeps: int = bounded(8, minimum=1, maximum=MAX_SUBSTEPS_LIMIT)
    # How many times overlapping pairs are re-checked per step. More passes
    # resolve chains (tank pushed into tank pushed into a wall) more fully.
    solver_iterations: int = bounded(4, minimum=1, maximum=MAX_SOLVER_ITERATIONS)
    # Bounciness of collisions: 0 = objects stop against each other, 1 = perfect bounce.
    restitution: float = bounded(0.0, minimum=0.0, maximum=1.0)


@dataclass(frozen=True)
class OffsetSettings:
    """A local offset in pixels; x = right, y = toward the object's rear (sprite space)."""

    x: float = 0.0
    y: float = 0.0


@dataclass(frozen=True)
class ColliderSettings:
    """A rectangular collider: size in world pixels, offset from the object's center, filtering."""

    width: float = bounded(56.0, minimum=MIN_COLLIDER_SIZE)
    height: float = bounded(66.0, minimum=MIN_COLLIDER_SIZE)
    offset: OffsetSettings = field(default_factory=OffsetSettings)
    layer: CollisionLayer = CollisionLayer.TANK
    mask: Tuple[CollisionLayer, ...] = (CollisionLayer.TANK, CollisionLayer.OBSTACLE, CollisionLayer.BOUNDARY)
