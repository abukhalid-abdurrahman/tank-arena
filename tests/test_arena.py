"""The Arena: building walls, obstacles and the floor from a level, world edges and spawn validation."""

import pygame
import pytest
from pygame.math import Vector2

from arena.arena import Arena, LevelError
from arena.ground import tile_texture
from arena.level_definition import SpawnPoint
from arena.obstacle_kind import ObstacleKind
from arena.obstacles import Obstacle, ObstacleFactory
from arena.walls import Wall, WallSegment
from arena_fixtures import make_level
from combat_fakes import FakeResources
from components.collider_component import ColliderComponent
from components.destructible_component import DestructibleComponent
from components.static_image_component import StaticImageComponent
from components.health_component import HealthComponent
from physics.collision_layers import CollisionLayer
from physics.physics_system import PhysicsSystem
from physics.shapes import MaskShape, RectangleShape
from physics_fixtures import make_body
from settings import ArenaSettings

TANK_FOOTPRINT = RectangleShape(56, 66)
SETTINGS = ArenaSettings()

# 10 x 6 cells of 40 px = 400 x 240: smaller than any window, on purpose.
FORT = [
    "##########",
    "#........#",
    "#..c.#.r.#",
    "#....#.b.#",
    "#........#",
    "##########",
]
FORT_SPAWNS = (SpawnPoint(1, 2, 2), SpawnPoint(2, 8.5, 1.5))


def build_arena(rows=FORT, spawns=FORT_SPAWNS, resources=None):
    return Arena(make_level(rows, spawns=spawns), SETTINGS, (resources or FakeResources()).get_image)


def populated(rows=FORT, spawns=FORT_SPAWNS):
    arena = build_arena(rows, spawns)
    physics = PhysicsSystem(solver_iterations=4, restitution=0.0, bounds=arena.bounds)
    spawned = []

    def spawn(game_object):
        spawned.append(game_object)
        if game_object.has_component(ColliderComponent):
            physics.add(game_object)
        return game_object

    arena.populate(spawn)
    return arena, physics, spawned


def of_type(objects, kind):
    return [game_object for game_object in objects if isinstance(game_object, kind)]


# --- Building the world -------------------------------------------------------------


def test_the_world_is_as_big_as_the_level_not_the_window():
    arena = build_arena()

    assert arena.size == (400, 240)
    assert (arena.bounds.right, arena.bounds.bottom) == (400, 240)


def test_walls_are_drawn_per_row_run_and_collide_as_merged_blocks_never_one_object_per_tile():
    _, _, spawned = populated()

    wall_cells = sum(row.count("#") for row in FORT)
    segments, walls = of_type(spawned, WallSegment), of_type(spawned, Wall)
    # Rows 0 and 5 are one run each; rows 1-4 have the left and right border, rows 2-3 also the inner wall.
    assert len(segments) == 2 + 4 * 2 + 2
    # Top, bottom, left side, right side and the inner 1x2 wall.
    assert len(walls) == 5
    assert len(segments) + len(walls) < wall_cells


def test_wall_segments_stand_on_their_row_and_span_their_run():
    _, _, spawned = populated()

    top_row = next(segment for segment in of_type(spawned, WallSegment) if segment.transform.position.y == 40)
    assert top_row.transform.position == Vector2(200, 40)
    assert top_row.get_component(StaticImageComponent).screen_rect() == pygame.Rect(0, 0, 400, 40)


def test_every_obstacle_in_the_grid_is_created_at_its_cell_center():
    _, _, spawned = populated()

    obstacles = {(obstacle.kind, tuple(obstacle.transform.position)) for obstacle in of_type(spawned, Obstacle)}
    assert obstacles == {
        (ObstacleKind.CRATE, (140, 100)),
        (ObstacleKind.THREE_ROCKS, (300, 100)),
        (ObstacleKind.OIL_BARREL, (300, 140)),
    }


def test_all_scenery_is_static_and_on_the_obstacle_layer():
    _, physics, spawned = populated()

    colliders = [game_object.get_component(ColliderComponent) for game_object in physics.objects]
    assert len(colliders) == len(of_type(spawned, Wall)) + len(of_type(spawned, Obstacle))
    assert all(collider.is_static and collider.layer is CollisionLayer.OBSTACLE for collider in colliders)


def test_populating_twice_is_refused_so_walls_are_never_duplicated():
    arena, _, spawned = populated()

    with pytest.raises(RuntimeError, match="already created"):
        arena.populate(lambda game_object: game_object)
    assert arena.objects == tuple(spawned)


def test_the_floor_is_baked_once_into_one_surface_of_the_world_size():
    resources = FakeResources()
    arena = build_arena(resources=resources)
    screen = pygame.Surface((640, 360))

    arena.render_floor(screen)
    arena.render_floor(screen)

    assert screen.get_at((399, 239)).g > 0 and screen.get_at((401, 241))[:3] == (0, 0, 0)
    # The grass and the tileset were fetched once, while building, not per frame.
    assert resources.image_requests.count(arena.level.ground.sprite) == 1


def test_restoring_brings_back_only_the_destroyed_obstacles_at_their_cells():
    arena, _, spawned = populated()
    by_kind = {obstacle.kind: obstacle for obstacle in of_type(spawned, Obstacle)}
    crate, rocks, barrel = (by_kind[kind] for kind in (ObstacleKind.CRATE, ObstacleKind.THREE_ROCKS, ObstacleKind.OIL_BARREL))
    walls = of_type(spawned, Wall)
    crate.get_component(HealthComponent).take_damage(SETTINGS.crate.max_health)
    added = []

    restored = arena.restore_obstacles(lambda game_object: added.append(game_object) or game_object)

    (new_crate,) = restored
    assert added == [new_crate]
    assert (new_crate.kind, new_crate.transform.position) == (ObstacleKind.CRATE, crate.transform.position)
    assert new_crate.get_component(HealthComponent).fraction == 1.0
    assert rocks in arena.objects and barrel in arena.objects and new_crate in arena.objects
    assert crate not in arena.objects and all(wall in arena.objects for wall in walls)


def test_restoring_with_nothing_destroyed_creates_nothing():
    arena, _, _ = populated()
    before = arena.objects

    assert arena.restore_obstacles(lambda game_object: game_object) == ()
    assert arena.objects == before


# --- Collisions with the scenery -------------------------------------------------------


def test_a_tank_cannot_drive_through_a_wall():
    _, physics, _ = populated()
    tank = make_body((140, 150), size=(30, 30), velocity=(150, 0))
    physics.add(tank)

    for _ in range(240):
        physics.step(1 / 120)

    # The inner wall occupies x 200..240 on rows 2-3; the tank stops at its left face.
    assert tank.transform.position.x == pytest.approx(200 - 15, abs=0.5)


def test_the_rock_pile_collides_by_its_pixels_and_the_crate_by_its_box():
    _, _, spawned = populated()
    by_kind = {obstacle.kind: obstacle for obstacle in of_type(spawned, Obstacle)}

    assert isinstance(by_kind[ObstacleKind.THREE_ROCKS].get_component(ColliderComponent).shape, MaskShape)
    assert by_kind[ObstacleKind.CRATE].get_component(ColliderComponent).shape == RectangleShape(48, 48)


# --- Obstacles ------------------------------------------------------------------------------


def test_obstacle_kinds_prepare_their_image_and_shape_once_and_share_them():
    factory = ObstacleFactory(SETTINGS, FakeResources().get_image)

    first, second = (factory.create(ObstacleKind.THREE_ROCKS, Vector2(0, 0)) for _ in range(2))

    assert first.get_component(ColliderComponent).shape is second.get_component(ColliderComponent).shape
    assert factory.image(ObstacleKind.THREE_ROCKS).get_size() == (96, 96)  # longest side = configured size


@pytest.mark.parametrize(
    "kind, destructible", [(ObstacleKind.CRATE, True), (ObstacleKind.OIL_BARREL, True), (ObstacleKind.THREE_ROCKS, False)]
)
def test_crates_and_barrels_have_health_rocks_do_not(kind, destructible):
    obstacle = ObstacleFactory(SETTINGS, FakeResources().get_image).create(kind, Vector2())

    assert obstacle.has_component(HealthComponent) is destructible
    assert obstacle.has_component(DestructibleComponent) is destructible


def test_a_destructible_obstacle_is_destroyed_and_reported_when_its_health_runs_out():
    reported = []
    crate = ObstacleFactory(SETTINGS, FakeResources().get_image, reported.append).create(ObstacleKind.CRATE, Vector2(5, 6))

    crate.get_component(HealthComponent).take_damage(SETTINGS.crate.max_health)

    assert crate.is_destroyed
    assert [event.position for event in reported] == [Vector2(5, 6)]


def test_sprite_padding_is_trimmed_before_scaling():
    padded = pygame.Surface((100, 100), pygame.SRCALPHA)
    padded.fill((200, 100, 50, 255), pygame.Rect(25, 40, 50, 20))  # a 50x20 visible box in a 100x100 sprite

    factory = ObstacleFactory(SETTINGS, lambda sprite_id: padded)

    assert factory.image(ObstacleKind.CRATE).get_size() == (50, 20)  # crate size 50: 50x20 scaled by 1


# --- Spawn points ----------------------------------------------------------------------------


def test_a_free_spawn_point_is_returned_as_a_pose():
    arena, physics, _ = populated(spawns=(SpawnPoint(1, 2, 2, 90),))

    pose = arena.require_free_spawn(1, physics, TANK_FOOTPRINT)

    assert pose.position == Vector2(80, 80) and pose.direction_degrees == 90


@pytest.mark.parametrize(
    "spawn, blocker",
    [
        (SpawnPoint(1, 4.5, 4), "Wall"),  # the 56 px hull reaches into the inner wall
        (SpawnPoint(1, 2.5, 2.5), "Obstacle"),  # right next to the crate
        (SpawnPoint(1, 8.5, 1.5), "Wall"),  # the outer wall in the corner
    ],
    ids=["next to the inner wall", "on top of the crate", "in a corner"],
)
def test_a_spawn_point_without_room_for_a_tank_is_reported_with_what_blocks_it(spawn, blocker):
    arena, physics, _ = populated(spawns=(spawn,))

    with pytest.raises(LevelError, match=f"spawn point of player 1 in level 'Test level' is blocked by .*{blocker}"):
        arena.require_free_spawn(1, physics, TANK_FOOTPRINT)


def test_a_spawn_point_on_top_of_the_other_tank_is_blocked():
    arena, physics, _ = populated(spawns=(SpawnPoint(1, 2, 2), SpawnPoint(2, 2, 2.5)))
    first = make_body(arena.require_free_spawn(1, physics, TANK_FOOTPRINT).position, size=(56, 66))
    physics.add(first)

    with pytest.raises(LevelError, match="blocked by GameObject"):
        arena.require_free_spawn(2, physics, TANK_FOOTPRINT)


def test_a_spawn_point_hanging_over_the_arena_edge_is_blocked():
    open_rows = ["." * 10] * 6
    arena, physics, _ = populated(rows=open_rows, spawns=(SpawnPoint(1, 0.5, 3),))

    with pytest.raises(LevelError, match="the edge of the arena"):
        arena.require_free_spawn(1, physics, TANK_FOOTPRINT)


def test_the_floor_is_fully_opaque_whatever_the_display_format():
    # Regression: a floor built in the display's format (which has an alpha
    # channel on macOS) stayed transparent, and the window showed black.
    texture = pygame.Surface((64, 64), pygame.SRCALPHA)
    texture.fill((40, 150, 60, 255))

    floor = tile_texture(texture, (300, 200), texture_size=32)

    assert floor.get_size() == (300, 200)
    assert {tuple(floor.get_at((x, y))) for x in (0, 150, 299) for y in (0, 100, 199)} == {(40, 150, 60, 255)}
