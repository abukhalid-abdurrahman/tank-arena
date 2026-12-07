"""The Arena: the battlefield of one round, built from a level definition."""

from dataclasses import dataclass
from typing import Callable, Optional, Tuple

import pygame
from pygame.math import Vector2

import strings
from arena.ground import tile_texture
from arena.level_definition import LevelDefinition
from arena.obstacles import ImageSource, ObstacleFactory
from arena.wall_tiles import cut_wall_pieces
from arena.walls import build_wall_segments, build_walls
from components.destructible_component import DestroyedListener
from game_objects.game_object import GameObject
from physics.collision_detection import polygon_bounds
from physics.collision_layers import CollisionLayer
from physics.physics_system import PhysicsSystem
from physics.shapes import CollisionShape, PlacedShape
from physics.world_bounds import WorldBounds
from resources.asset_catalog import SpriteId
from settings.arena_settings import ArenaSettings
from settings.settings_loader import SettingsError

WALL_TILESET = SpriteId.STONE_WALL_TILESET

SpawnFunction = Callable[[GameObject], GameObject]

# A tank may not start inside a wall, an obstacle or the other tank.
SPAWN_BLOCKING_LAYERS = CollisionLayer.OBSTACLE | CollisionLayer.TANK


class LevelError(SettingsError):
    """The level is well-formed but cannot be played (e.g. a spawn point is blocked)."""


@dataclass(frozen=True)
class SpawnPose:
    """Where and facing which way a tank starts."""

    position: Vector2
    direction_degrees: float


class Arena:
    """Turns a ``LevelDefinition`` into the world of a round.

    Responsibilities, and only these:

    * the world's **size and edge** (``bounds``): taken from the level, not
      from the window,
    * the **floor**: the ground texture baked once into one surface,
    * the **scenery**: wall segments (drawn per row run), merged wall
      colliders and obstacles, created through the scene's ``spawn``
      function like every other object,
    * the **spawn points**, and a check that each one leaves room for a tank.

    What the Arena is *not*: it does not run physics, draw objects, judge
    the round or know about tanks beyond "a shape that must fit". The
    scene keeps orchestrating, the PhysicsSystem keeps colliding, and the
    GameObjectCollection keeps drawing. That keeps the Arena from becoming
    a God object that owns the whole game.

    Lifetime: one Arena per round, like the scene that owns it. Its objects
    are ordinary scene objects, so the scene's normal cleanup removes them,
    and a new round builds a fresh, untouched arena (crates that were shot
    are back). ``populate`` refuses to run twice, so walls can never be
    duplicated.

    Every prepared image is made once per arena: the floor, the eleven wall
    pieces, one image per obstacle kind and one pixel mask for the rocks.
    """

    def __init__(
        self,
        level: LevelDefinition,
        settings: ArenaSettings,
        images: ImageSource,
        on_obstacle_destroyed: Optional[DestroyedListener] = None,
    ) -> None:
        self._level = level
        self._settings = settings
        ground = level.ground
        self._floor = tile_texture(images(ground.sprite), level.pixel_size, ground.texture_size)
        self._wall_pieces = cut_wall_pieces(images(WALL_TILESET), level.tile_size)
        self._obstacles = ObstacleFactory(settings, images, on_obstacle_destroyed)
        self._objects: Tuple[GameObject, ...] = ()

    @property
    def level(self) -> LevelDefinition:
        return self._level

    @property
    def size(self) -> Tuple[int, int]:
        return self._level.pixel_size

    @property
    def bounds(self) -> WorldBounds:
        return WorldBounds.from_size(self.size)

    @property
    def objects(self) -> Tuple[GameObject, ...]:
        """The walls and obstacles this arena created (destroyed ones included until the round ends)."""
        return self._objects

    def populate(self, spawn: SpawnFunction) -> Tuple[GameObject, ...]:
        """Create every wall and obstacle of the level, through the scene's ``spawn``."""
        if self._objects:
            raise RuntimeError(strings.ARENA_ALREADY_POPULATED)
        level, settings = self._level, self._settings
        walls = level.wall_cells
        scenery = [
            *build_wall_segments(walls, self._wall_pieces, level.tile_size),
            *build_walls(walls, level.tile_size, settings.wall_layer, settings.wall_mask),
            *(self._obstacles.create(kind, level.cell_center(cell)) for kind, cell in level.obstacles),
        ]
        self._objects = tuple(spawn(game_object) for game_object in scenery)
        return self._objects

    def render_floor(self, surface: pygame.Surface) -> None:
        surface.blit(self._floor, (0, 0))

    def spawn_pose(self, player_id: int) -> SpawnPose:
        spawn = self._level.spawn_for(player_id)
        return SpawnPose(self._level.spawn_position(spawn), spawn.direction_degrees)

    def require_free_spawn(self, player_id: int, physics: PhysicsSystem, footprint: CollisionShape) -> SpawnPose:
        """Return the player's spawn pose, or fail clearly if ``footprint`` does not fit there.

        Uses the PhysicsSystem's own overlap query, so "fits" means exactly
        what it means in the simulation: no wall, obstacle (pixel-precise
        for rocks) or tank underneath, and fully inside the world.
        """
        pose = self.spawn_pose(player_id)
        blockers = [
            type(blocker).__name__
            for blocker in physics.overlapping(footprint, pose.position, SPAWN_BLOCKING_LAYERS, pose.direction_degrees)
        ]
        occupied = polygon_bounds(PlacedShape(footprint, pose.position, pose.direction_degrees).polygon())
        if self.bounds.correction_for(occupied).length_squared() > 0:
            blockers.append(strings.ARENA_EDGE)
        if blockers:
            raise LevelError(
                strings.LEVEL_SPAWN_BLOCKED.format(
                    player_id=player_id, level=self._level.name, blockers=", ".join(blockers)
                )
            )
        return pose
