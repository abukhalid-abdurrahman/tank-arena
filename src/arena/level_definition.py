"""A level as data: grid size, ground, walls, obstacles and spawn points.

Levels live in ``config/levels/*.json`` and are loaded with the same
validating loader as ``settings.json``: the dataclasses below are the
schema. The layout is an ASCII grid, one string per row, so a level file
*looks like* the arena it describes::

    "tiles": [
      "################",
      "#..............#",
      "#..c.......r...#",
      "################"
    ]

A level is pure data. It knows nothing about sprites, colliders or
physics. ``Arena`` turns it into a playable world, and the same file
could drive a level preview or a test without pygame.
"""

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import FrozenSet, Iterable, Mapping, Tuple

from pygame.math import Vector2

import strings
from arena.obstacle_kind import ObstacleKind
from resources.asset_catalog import SpriteId
from settings.schema import bounded, required
from settings.settings_loader import SettingsError, load_section

Cell = Tuple[int, int]  # (column, row)

MIN_TILE_SIZE = 8
MAX_TILE_SIZE = 256
MIN_TEXTURE_SIZE = 16
# Two tanks and room to manoeuvre need at least this many cells each way.
MIN_COLUMNS = 4
MIN_ROWS = 4
FULL_TURN_DEGREES = 360.0


class TileSymbol(Enum):
    """The characters a level grid may contain."""

    EMPTY = "."
    WALL = "#"
    CRATE = "c"
    OIL_BARREL = "b"
    THREE_ROCKS = "r"


OBSTACLE_SYMBOLS: Mapping[TileSymbol, ObstacleKind] = {
    TileSymbol.CRATE: ObstacleKind.CRATE,
    TileSymbol.OIL_BARREL: ObstacleKind.OIL_BARREL,
    TileSymbol.THREE_ROCKS: ObstacleKind.THREE_ROCKS,
}
_KNOWN_SYMBOLS = {symbol.value: symbol for symbol in TileSymbol}


@dataclass(frozen=True)
class GroundSettings:
    """The seamless texture repeated under the whole arena."""

    sprite: SpriteId = SpriteId.GRASS
    # Side length, in pixels, of one repetition of the texture in the arena.
    texture_size: int = bounded(256, minimum=MIN_TEXTURE_SIZE)


@dataclass(frozen=True)
class SpawnPoint:
    """Where a player's tank starts, in *grid* units: (3, 9) is the corner shared by four cells.

    Grid units keep a level valid if its tile size changes; a whole number
    puts the tank between cells, ``.5`` on a cell center.
    """

    player_id: int = required(minimum=1)
    column: float = required(minimum=0.0)
    row: float = required(minimum=0.0)
    # Degrees clockwise from "up", like every direction in the game.
    direction_degrees: float = bounded(0.0, minimum=0.0, maximum=FULL_TURN_DEGREES)


@dataclass(frozen=True)
class LevelDefinition:
    """One arena layout. Validated on creation, so an Arena never sees a malformed level."""

    name: str = required()
    tiles: Tuple[str, ...] = required(minimum=MIN_ROWS)
    spawns: Tuple[SpawnPoint, ...] = required(minimum=1)
    # Side of one grid cell in world pixels: the level is columns x rows cells.
    tile_size: int = bounded(40, minimum=MIN_TILE_SIZE, maximum=MAX_TILE_SIZE)
    ground: GroundSettings = field(default_factory=GroundSettings)

    def __post_init__(self) -> None:
        self._validate_grid()
        self._validate_spawns()

    # --- Size ----------------------------------------------------------------

    @property
    def columns(self) -> int:
        return len(self.tiles[0])

    @property
    def rows(self) -> int:
        return len(self.tiles)

    @property
    def pixel_size(self) -> Tuple[int, int]:
        """The arena's size in world pixels; this, not the window, is the world's edge."""
        return self.columns * self.tile_size, self.rows * self.tile_size

    # --- Contents --------------------------------------------------------------

    def symbol_at(self, cell: Cell) -> TileSymbol:
        column, row = cell
        return _KNOWN_SYMBOLS[self.tiles[row][column]]

    def cells_with(self, symbol: TileSymbol) -> Tuple[Cell, ...]:
        """Every cell holding ``symbol``, row by row (top to bottom, left to right)."""
        return tuple(
            (column, row)
            for row, line in enumerate(self.tiles)
            for column, character in enumerate(line)
            if character == symbol.value
        )

    @property
    def wall_cells(self) -> FrozenSet[Cell]:
        return frozenset(self.cells_with(TileSymbol.WALL))

    @property
    def obstacles(self) -> Tuple[Tuple[ObstacleKind, Cell], ...]:
        return tuple(
            (kind, cell) for symbol, kind in OBSTACLE_SYMBOLS.items() for cell in self.cells_with(symbol)
        )

    def cell_center(self, cell: Cell) -> Vector2:
        column, row = cell
        return Vector2((column + 0.5) * self.tile_size, (row + 0.5) * self.tile_size)

    # --- Spawns ------------------------------------------------------------------

    def spawn_for(self, player_id: int) -> SpawnPoint:
        return next(spawn for spawn in self.spawns if spawn.player_id == player_id)

    def spawn_position(self, spawn: SpawnPoint) -> Vector2:
        return Vector2(spawn.column * self.tile_size, spawn.row * self.tile_size)

    # --- Validation ----------------------------------------------------------------

    def _validate_grid(self) -> None:
        if len(self.tiles) < MIN_ROWS:
            raise ValueError(strings.LEVEL_TOO_SHORT.format(minimum=MIN_ROWS, rows=len(self.tiles)))
        if self.columns < MIN_COLUMNS:
            raise ValueError(strings.LEVEL_TOO_NARROW.format(minimum=MIN_COLUMNS, columns=self.columns))
        for row, line in enumerate(self.tiles):
            if len(line) != self.columns:
                raise ValueError(strings.LEVEL_ROWS_UNEVEN.format(columns=self.columns, row=row, actual=len(line)))
            for column, character in enumerate(line):
                if character not in _KNOWN_SYMBOLS:
                    raise ValueError(
                        strings.LEVEL_UNKNOWN_SYMBOL.format(
                            symbol=character, column=column, row=row, known=" ".join(_KNOWN_SYMBOLS)
                        )
                    )

    def _validate_spawns(self) -> None:
        player_ids = [spawn.player_id for spawn in self.spawns]
        if len(player_ids) != len(set(player_ids)):
            raise ValueError(strings.LEVEL_DUPLICATE_SPAWNS.format(player_ids=player_ids))
        for spawn in self.spawns:
            if not (spawn.column < self.columns and spawn.row < self.rows):
                raise ValueError(
                    strings.LEVEL_SPAWN_OUTSIDE.format(
                        player_id=spawn.player_id,
                        column=spawn.column,
                        row=spawn.row,
                        columns=self.columns,
                        rows=self.rows,
                    )
                )
            symbol = self.symbol_at((int(spawn.column), int(spawn.row)))
            if symbol is not TileSymbol.EMPTY:
                raise ValueError(
                    strings.LEVEL_SPAWN_ON_WALL.format(
                        player_id=spawn.player_id, column=spawn.column, row=spawn.row, symbol=symbol.value
                    )
                )


def load_level(path: Path, player_ids: Iterable[int]) -> LevelDefinition:
    """Load and validate a level file, and check that every battle player has a spawn point.

    Whether a spawn point leaves enough *room* for a tank depends on the
    tank's collider, so that is checked by the Arena with the PhysicsSystem.
    """
    level = load_section(path, LevelDefinition)
    missing = sorted(set(player_ids) - {spawn.player_id for spawn in level.spawns})
    if missing:
        raise SettingsError(strings.LEVEL_SPAWN_MISSING.format(path=path, player_ids=missing))
    return level


def require_level_fits_window(level: LevelDefinition, path: Path, window_size: Tuple[int, int]) -> None:
    """Refuse a level the window cannot show whole.

    The world is drawn 1:1 in window pixels; there is no camera or scaling.
    A larger level would simply be cut off, hiding walls, a tank's spawn
    point or a bonus, so it is an error at startup rather than at play time.
    A smaller level is fine: the space around it is left black.
    """
    (level_width, level_height), (window_width, window_height) = level.pixel_size, window_size
    if level_width > window_width or level_height > window_height:
        raise SettingsError(
            strings.LEVEL_LARGER_THAN_WINDOW.format(
                path=path,
                level_width=level_width,
                level_height=level_height,
                window_width=window_width,
                window_height=window_height,
            )
        )
