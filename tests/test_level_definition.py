"""Level files: schema validation, grid queries, spawn points, and the shipped level's fairness."""

import json

import pytest
from pygame.math import Vector2

from arena.level_definition import (
    GroundSettings,
    LevelDefinition,
    SpawnPoint,
    TileSymbol,
    load_level,
    require_level_fits_window,
)
from arena.obstacle_kind import ObstacleKind
from arena_fixtures import FACING_SPAWNS, make_level
from paths import LEVELS_DIR, SETTINGS_FILE
from settings import SettingsError, load_settings

SHIPPED_LEVEL = LEVELS_DIR / load_settings(SETTINGS_FILE).battle.arena.level
SMALL_GRID = ["######", "#.c..#", "#..r.#", "######"]


def write_level(tmp_path, **overrides):
    level = {
        "name": "Written",
        "tiles": SMALL_GRID,
        "spawns": [{"player_id": 1, "column": 1.5, "row": 1.5}, {"player_id": 2, "column": 4.5, "row": 2.5}],
        **overrides,
    }
    path = tmp_path / "level.json"
    path.write_text(json.dumps(level), encoding="utf-8")
    return path


def test_the_shipped_level_loads_for_both_players():
    level = load_level(SHIPPED_LEVEL, [1, 2])

    assert level.pixel_size == (1280, 720)  # 32 x 18 cells of 40 px: exactly the default window
    assert {spawn.player_id for spawn in level.spawns} == {1, 2}


def test_the_shipped_level_is_a_mirror_image_so_neither_player_has_an_advantage():
    level = load_level(SHIPPED_LEVEL, [1, 2])

    assert all(row == row[::-1] for row in level.tiles)
    first, second = level.spawn_for(1), level.spawn_for(2)
    assert first.column + second.column == level.columns
    assert first.row == second.row
    assert (first.direction_degrees + second.direction_degrees) % 360 == 0  # facing each other


def test_the_shipped_level_is_enclosed_by_walls():
    level = load_level(SHIPPED_LEVEL, [1, 2])

    border = {*level.tiles[0], *level.tiles[-1], *(row[0] for row in level.tiles), *(row[-1] for row in level.tiles)}
    assert border == {TileSymbol.WALL.value}


def test_the_shipped_level_uses_every_kind_of_obstacle():
    level = load_level(SHIPPED_LEVEL, [1, 2])

    assert {kind for kind, _ in level.obstacles} == set(ObstacleKind)


def test_grid_queries_report_walls_obstacles_and_cell_centers():
    level = make_level(SMALL_GRID, spawns=[SpawnPoint(1, 1.5, 1.5)])

    assert (level.columns, level.rows) == (6, 4)
    assert len(level.wall_cells) == 16
    assert level.obstacles == ((ObstacleKind.CRATE, (2, 1)), (ObstacleKind.THREE_ROCKS, (3, 2)))
    assert level.cell_center((2, 1)) == Vector2(100, 60)


def test_spawn_points_are_in_grid_units():
    level = make_level(["." * 32] * 18, tile_size=40)

    assert level.spawn_position(level.spawn_for(1)) == Vector2(160, 360)
    assert level.spawn_position(level.spawn_for(2)) == Vector2(1120, 360)


def test_left_out_keys_take_their_defaults(tmp_path):
    level = load_level(write_level(tmp_path), [1, 2])

    assert level.tile_size == 40
    assert level.ground == GroundSettings()
    assert level.spawn_for(2).direction_degrees == 0.0


@pytest.mark.parametrize(
    "overrides, message",
    [
        ({"tiles": ["######", "#..#", "#....#", "######"]}, "row 1 has 4"),
        ({"tiles": ["######", "#.x..#", "#....#", "######"]}, "unknown tile symbol 'x' at column 2, row 1"),
        ({"tiles": ["######", "######"]}, "at least 4 item(s)"),
        ({"tiles": ["###", "#.#", "#.#", "###"]}, "at least 4 columns"),
        (
            {"spawns": [{"player_id": 1, "column": 9, "row": 1}, {"player_id": 2, "column": 1.5, "row": 1.5}]},
            "player 1 at (9.0, 1.0) lies outside the 6x4 grid",
        ),
        (
            {"spawns": [{"player_id": 1, "column": 0.5, "row": 0.5}, {"player_id": 2, "column": 1.5, "row": 1.5}]},
            "inside a non-empty cell '#'",
        ),
        (
            {"spawns": [{"player_id": 1, "column": 2.5, "row": 1.5}, {"player_id": 2, "column": 1.5, "row": 1.5}]},
            "inside a non-empty cell 'c'",
        ),
        (
            {"spawns": [{"player_id": 1, "column": 1.5, "row": 1.5}, {"player_id": 1, "column": 4.5, "row": 2.5}]},
            "only one spawn point",
        ),
        ({"spawns": [{"player_id": 1, "column": 1.5}]}, "Missing required setting(s) in 'spawns[0]': row"),
        ({"tile_size": 4}, "'tile_size' must be >= 8"),
        ({"ground": {"sprite": "MUD"}}, "'ground.sprite' must be one of"),
        ({"walls": []}, "Unknown setting(s) in '<root>': walls"),
    ],
    ids=[
        "uneven rows",
        "unknown symbol",
        "too few rows",
        "too few columns",
        "spawn outside the grid",
        "spawn on a wall",
        "spawn on an obstacle",
        "two spawns for one player",
        "spawn without a row",
        "tiny tiles",
        "unknown ground sprite",
        "typo in a key",
    ],
)
def test_invalid_level_files_fail_with_a_message_naming_the_problem(tmp_path, overrides, message):
    with pytest.raises(SettingsError) as error:
        load_level(write_level(tmp_path, **overrides), [1, 2])

    assert message in str(error.value)


def test_every_battle_player_needs_a_spawn_point(tmp_path):
    path = write_level(tmp_path, spawns=[{"player_id": 1, "column": 1.5, "row": 1.5}])

    with pytest.raises(SettingsError, match=r"no spawn point for player\(s\) \[2\]"):
        load_level(path, [1, 2])


@pytest.mark.parametrize(
    "window_size", [(1280, 720), (1920, 1080)], ids=["exactly the level's size", "larger: black border"]
)
def test_a_level_that_fits_the_window_is_accepted(window_size):
    require_level_fits_window(load_level(SHIPPED_LEVEL, [1, 2]), SHIPPED_LEVEL, window_size)


@pytest.mark.parametrize("window_size", [(1279, 720), (1280, 719), (640, 480)], ids=["too narrow", "too short", "both"])
def test_a_level_larger_than_the_window_fails_instead_of_being_cut_off(window_size):
    level = load_level(SHIPPED_LEVEL, [1, 2])

    with pytest.raises(SettingsError, match=r"is 1280x720 px but the window is \d+x\d+"):
        require_level_fits_window(level, SHIPPED_LEVEL, window_size)


def test_level_built_in_code_is_validated_too():
    with pytest.raises(ValueError, match="unknown tile symbol"):
        LevelDefinition(name="Bad", tiles=("....", "..?.", "....", "...."), spawns=FACING_SPAWNS)
