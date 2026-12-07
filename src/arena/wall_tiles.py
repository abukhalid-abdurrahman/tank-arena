"""Stone wall tileset: where each piece is in the sheet, and which piece a wall cell uses.

The sheet (``stone_wall_tileset.png``, 256x256) is a 4x4 grid of 64 px
cells, but the pieces do not fill their cells and some span two cells.
Cutting it into a blind 4x4 grid would leave transparent gaps between
neighbouring walls. Instead, every piece is declared explicitly below,
as the rectangle around its *opaque* pixels (measured once from the
sheet). Each piece is then stretched to exactly one level cell, so
neighbouring pieces meet edge to edge.

Layout of the sheet::

    row 0:  pillar (single block)
    rows 1-2, column 0:  a 2-cell vertical wall, cut into its top and bottom half
    rows 1-2, columns 1-2:  a closed ring = the four corners
    row 3:  a horizontal wall: left end, two middle variants, right end

The sheet has no T-junction or crossing pieces. Cells with three or four
wall neighbours fall back to the pillar block, which reads as a
reinforced joint. Levels are designed to need few of them.

Choosing a piece from the neighbouring cells is called *autotiling*. It
is a pure function of the wall layout, so it is tested without pygame
and without the sheet.
"""

from enum import Enum, auto
from typing import AbstractSet, Dict, Mapping, Tuple

import pygame

Cell = Tuple[int, int]  # (column, row)
SourceRect = Tuple[int, int, int, int]  # x, y, width, height in the sheet
# Which neighbours are walls: (north, south, east, west).
NeighbourKey = Tuple[bool, bool, bool, bool]


class WallPiece(Enum):
    PILLAR = auto()
    HORIZONTAL_LEFT = auto()
    HORIZONTAL_MIDDLE = auto()
    HORIZONTAL_MIDDLE_ALTERNATE = auto()
    HORIZONTAL_RIGHT = auto()
    VERTICAL_TOP = auto()
    VERTICAL_BOTTOM = auto()
    CORNER_TOP_LEFT = auto()
    CORNER_TOP_RIGHT = auto()
    CORNER_BOTTOM_LEFT = auto()
    CORNER_BOTTOM_RIGHT = auto()


WALL_PIECE_SOURCE_RECTS: Mapping[WallPiece, SourceRect] = {
    WallPiece.PILLAR: (16, 16, 36, 36),
    WallPiece.VERTICAL_TOP: (12, 68, 46, 58),
    WallPiece.VERTICAL_BOTTOM: (12, 126, 46, 58),
    WallPiece.CORNER_TOP_LEFT: (68, 68, 56, 56),
    WallPiece.CORNER_TOP_RIGHT: (132, 68, 56, 56),
    WallPiece.CORNER_BOTTOM_LEFT: (68, 132, 56, 60),
    WallPiece.CORNER_BOTTOM_RIGHT: (132, 132, 60, 60),
    WallPiece.HORIZONTAL_LEFT: (16, 196, 44, 52),
    WallPiece.HORIZONTAL_MIDDLE: (68, 200, 56, 48),
    WallPiece.HORIZONTAL_MIDDLE_ALTERNATE: (132, 200, 56, 48),
    WallPiece.HORIZONTAL_RIGHT: (200, 196, 44, 52),
}

# Neighbours (north, south, east, west) -> piece. Every key not listed (no neighbours, T-junctions,
# crossings) is a pillar. Vertical middles are resolved separately, because
# they alternate between the two halves of the 2-cell vertical piece.
_PIECE_BY_NEIGHBOURS: Mapping[NeighbourKey, WallPiece] = {
    (False, True, True, False): WallPiece.CORNER_TOP_LEFT,
    (False, True, False, True): WallPiece.CORNER_TOP_RIGHT,
    (True, False, True, False): WallPiece.CORNER_BOTTOM_LEFT,
    (True, False, False, True): WallPiece.CORNER_BOTTOM_RIGHT,
    (False, False, True, True): WallPiece.HORIZONTAL_MIDDLE,
    (False, False, True, False): WallPiece.HORIZONTAL_LEFT,
    (False, False, False, True): WallPiece.HORIZONTAL_RIGHT,
    (False, True, False, False): WallPiece.VERTICAL_TOP,
    (True, False, False, False): WallPiece.VERTICAL_BOTTOM,
}
_VERTICAL_MIDDLE: NeighbourKey = (True, True, False, False)


def neighbours_of(cell: Cell, walls: AbstractSet[Cell]) -> NeighbourKey:
    column, row = cell
    return (
        (column, row - 1) in walls,
        (column, row + 1) in walls,
        (column + 1, row) in walls,
        (column - 1, row) in walls,
    )


def autotile(walls: AbstractSet[Cell]) -> Dict[Cell, WallPiece]:
    """Choose the piece for every wall cell from its neighbours."""
    return {cell: _piece_for(cell, walls) for cell in walls}


def _piece_for(cell: Cell, walls: AbstractSet[Cell]) -> WallPiece:
    key = neighbours_of(cell, walls)
    if key == _VERTICAL_MIDDLE:
        return _vertical_middle_piece(cell, walls)
    piece = _PIECE_BY_NEIGHBOURS.get(key, WallPiece.PILLAR)
    # Two horizontal middle variants alternate so long walls do not look stamped.
    if piece is WallPiece.HORIZONTAL_MIDDLE and cell[0] % 2:
        return WallPiece.HORIZONTAL_MIDDLE_ALTERNATE
    return piece


def _vertical_middle_piece(cell: Cell, walls: AbstractSet[Cell]) -> WallPiece:
    """Pair vertical cells into top/bottom halves, counting from where the vertical run starts.

    The run starts either with a VERTICAL_TOP end (the first half of a
    pair) or with a corner or joint (then the first middle cell starts a
    new pair). Counting from the run's own start, not from the map's row
    parity, keeps every pair intact wherever the wall begins.
    """
    column, row = cell
    top = row
    while (column, top - 1) in walls:
        top -= 1
    starts_with_top_half = _piece_for((column, top), walls) is WallPiece.VERTICAL_TOP
    index = row - top if starts_with_top_half else row - top - 1
    return WallPiece.VERTICAL_TOP if index % 2 == 0 else WallPiece.VERTICAL_BOTTOM


def cut_wall_pieces(sheet: pygame.Surface, tile_size: int) -> Dict[WallPiece, pygame.Surface]:
    """Cut every piece out of the sheet and stretch it to one cell. Done once per arena, not per tile."""
    return {
        piece: pygame.transform.smoothscale(sheet.subsurface(pygame.Rect(rect)), (tile_size, tile_size))
        for piece, rect in WALL_PIECE_SOURCE_RECTS.items()
    }
