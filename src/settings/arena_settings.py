"""Arena configuration: which level is played, wall collision, and each obstacle kind.

The *layout* of an arena (walls, obstacle positions, spawn points, ground)
is level data and lives in ``config/levels/*.json``. This section holds
what is shared by every level: how a crate looks and how tough it is,
what walls collide with, how pixel-precise colliders are built.

Units: distances in world pixels.
"""

from dataclasses import dataclass, field
from typing import Mapping, Tuple

from arena.obstacle_kind import ColliderKind, ObstacleKind
from physics.collision_layers import CollisionLayer
from resources.asset_catalog import SpriteId
from settings.physics_settings import ColliderSettings
from settings.schema import bounded

MIN_OBSTACLE_SIZE = 4.0
MIN_HEALTH = 1.0
MAX_ALPHA = 255

# Walls and obstacles block tanks and stop shells. They are on the
# OBSTACLE layer, which is also what the bonus spawner keeps clear of.
OBSTACLE_MASK = (CollisionLayer.TANK, CollisionLayer.PROJECTILE)


def _obstacle_collider(width: float, height: float) -> ColliderSettings:
    return ColliderSettings(width=width, height=height, layer=CollisionLayer.OBSTACLE, mask=OBSTACLE_MASK)


@dataclass(frozen=True)
class ObstacleSettings:
    """One kind of obstacle: how it is drawn, how it collides, whether shells can destroy it."""

    sprite: SpriteId
    # Longest side of the drawn sprite, after its transparent padding is trimmed.
    size: float = bounded(48.0, minimum=MIN_OBSTACLE_SIZE)
    collider_kind: ColliderKind = ColliderKind.BOX
    # Layer and mask always apply. Width, height and offset are used by BOX
    # colliders only: a PIXEL_MASK collider takes its outline from the sprite.
    collider: ColliderSettings = field(default_factory=lambda: _obstacle_collider(40.0, 40.0))
    # Destructible obstacles get health and are destroyed by shells like tanks are.
    destructible: bool = False
    max_health: float = bounded(40.0, minimum=MIN_HEALTH)


@dataclass(frozen=True)
class ArenaSettings:
    """Level selection and the properties shared by every level."""

    # File name inside config/levels/.
    level: str = "twin_forts.json"
    # Layer and mask of the (merged) wall colliders; their size comes from the level grid.
    wall_layer: CollisionLayer = CollisionLayer.OBSTACLE
    wall_mask: Tuple[CollisionLayer, ...] = OBSTACLE_MASK
    # Pixel-mask colliders keep sprite pixels whose alpha is above this value,
    # so soft, half-transparent edges and shadows can be left out.
    pixel_mask_alpha_threshold: int = bounded(127, minimum=0, maximum=MAX_ALPHA - 1)
    crate: ObstacleSettings = field(
        default_factory=lambda: ObstacleSettings(
            sprite=SpriteId.CRATE, size=50.0, collider=_obstacle_collider(48.0, 48.0), destructible=True, max_health=40.0
        )
    )
    oil_barrel: ObstacleSettings = field(
        default_factory=lambda: ObstacleSettings(
            sprite=SpriteId.OIL_BARREL,
            size=42.0,
            collider=_obstacle_collider(38.0, 38.0),
            destructible=True,
            max_health=20.0,
        )
    )
    three_rocks: ObstacleSettings = field(
        default_factory=lambda: ObstacleSettings(
            sprite=SpriteId.THREE_ROCKS, size=96.0, collider_kind=ColliderKind.PIXEL_MASK, destructible=False
        )
    )

    def obstacle(self, kind: ObstacleKind) -> ObstacleSettings:
        return self._by_kind()[kind]

    def _by_kind(self) -> Mapping[ObstacleKind, ObstacleSettings]:
        return {
            ObstacleKind.CRATE: self.crate,
            ObstacleKind.OIL_BARREL: self.oil_barrel,
            ObstacleKind.THREE_ROCKS: self.three_rocks,
        }
