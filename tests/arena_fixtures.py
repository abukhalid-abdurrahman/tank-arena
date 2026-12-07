"""Levels for tests: built in code, so a test states exactly the layout it relies on."""

from arena.level_definition import LevelDefinition, SpawnPoint

COLUMNS, ROWS = 32, 18  # with 40 px cells: a 1280x720 world, the size of the default window
DIRECTION_RIGHT, DIRECTION_LEFT = 90.0, 270.0

# Facing each other across the middle of the arena: (160, 360) and (1120, 360).
FACING_SPAWNS = (SpawnPoint(1, 4, 9, DIRECTION_RIGHT), SpawnPoint(2, 28, 9, DIRECTION_LEFT))


def make_level(tiles, spawns=FACING_SPAWNS, name="Test level", tile_size=40):
    return LevelDefinition(name=name, tiles=tuple(tiles), spawns=tuple(spawns), tile_size=tile_size)


# No walls or obstacles at all: battle tests about tanks, shells and bonuses stay about those.
OPEN_LEVEL = make_level(["." * COLUMNS] * ROWS, name="Open field")
