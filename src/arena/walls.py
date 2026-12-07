"""Wall objects built from the level grid: what is drawn and what collides are separate.

Drawing and collision want different shapes for the same walls:

* **Drawing** is done per *row run*: every horizontal run of wall cells is
  pre-rendered once into one image and becomes one ``WallSegment``. There
  is no GameObject per tile, and one blit draws a whole run. One row per
  object (rather than one image for all walls) is what lets walls take
  part in Y-sorting: a tank can stand behind one wall row and in front of
  the next.
* **Collision** uses as few rectangles as possible (``merge_into_rectangles``):
  a vertical wall is one tall box, even though it is drawn as one segment
  per row.
"""

from typing import AbstractSet, Iterable, List, Mapping

import pygame
from pygame.math import Vector2

from arena.wall_geometry import Cell, horizontal_runs, merge_into_rectangles
from arena.wall_tiles import WallPiece, autotile
from components.collider_component import ColliderComponent
from components.static_image_component import StaticImageComponent
from game_objects.game_object import GameObject
from physics.collision_layers import CollisionLayer
from physics.shapes import RectangleShape


class WallSegment(GameObject):
    """A pre-rendered run of wall tiles in one row. Purely visual: the wall's collider is a ``Wall``."""

    def __init__(self, image: pygame.Surface, ground_point: Vector2) -> None:
        # The position is the bottom-center of the run: where the wall meets
        # the ground, which is its depth for Y-sorting.
        super().__init__(position=ground_point)
        self.add_component(StaticImageComponent(image))


class Wall(GameObject):
    """A solid, merged block of wall cells. Static (no body), invisible: WallSegments draw it."""

    def __init__(self, center: Vector2, size: Vector2, layer: CollisionLayer, mask: Iterable[CollisionLayer]) -> None:
        super().__init__(position=center)
        self.add_component(ColliderComponent(RectangleShape(size.x, size.y), layer, mask))


def build_wall_segments(
    walls: AbstractSet[Cell], pieces: Mapping[WallPiece, pygame.Surface], tile_size: int
) -> List[WallSegment]:
    tiles = autotile(walls)
    segments = []
    for run in horizontal_runs(walls):
        image = pygame.Surface((run.columns * tile_size, tile_size), pygame.SRCALPHA)
        for index, cell in enumerate(run.cells):
            image.blit(pieces[tiles[cell]], (index * tile_size, 0))
        ground_point = Vector2((run.column + run.columns / 2) * tile_size, (run.row + 1) * tile_size)
        segments.append(WallSegment(image, ground_point))
    return segments


def build_walls(
    walls: AbstractSet[Cell], tile_size: int, layer: CollisionLayer, mask: Iterable[CollisionLayer]
) -> List[Wall]:
    mask = tuple(mask)
    return [
        Wall(
            center=Vector2((rect.column + rect.columns / 2) * tile_size, (rect.row + rect.rows / 2) * tile_size),
            size=Vector2(rect.columns * tile_size, rect.rows * tile_size),
            layer=layer,
            mask=mask,
        )
        for rect in merge_into_rectangles(walls)
    ]
