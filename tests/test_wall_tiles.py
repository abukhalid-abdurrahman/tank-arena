"""Wall autotiling (pure: neighbours -> piece) and the tileset's declared source rectangles."""

import pygame
import pytest

from arena.wall_tiles import WALL_PIECE_SOURCE_RECTS, WallPiece, autotile, cut_wall_pieces

SHEET_SIZE = (256, 256)


def walls_from(*rows):
    """Wall cells drawn as ASCII, '#' = wall: easier to read than coordinate lists."""
    return {(column, row) for row, line in enumerate(rows) for column, character in enumerate(line) if character == "#"}


def pieces_as_rows(tiles, rows):
    return [[tiles.get((column, row)) for column in range(len(line))] for row, line in enumerate(rows)]


P = WallPiece


@pytest.mark.parametrize(
    "rows, cell, expected",
    [
        (["#"], (0, 0), P.PILLAR),
        (["##"], (0, 0), P.HORIZONTAL_LEFT),
        (["##"], (1, 0), P.HORIZONTAL_RIGHT),
        (["#", "#"], (0, 0), P.VERTICAL_TOP),
        (["#", "#"], (0, 1), P.VERTICAL_BOTTOM),
        (["##", "#."], (0, 0), P.CORNER_TOP_LEFT),
        (["##", ".#"], (1, 0), P.CORNER_TOP_RIGHT),
        (["#.", "##"], (0, 1), P.CORNER_BOTTOM_LEFT),
        ([".#", "##"], (1, 1), P.CORNER_BOTTOM_RIGHT),
        (["###", ".#."], (1, 0), P.PILLAR),  # T-junction: no such piece in the sheet
        ([".#.", "###", ".#."], (1, 1), P.PILLAR),  # crossing
    ],
    ids=[
        "isolated",
        "left end",
        "right end",
        "top end",
        "bottom end",
        "top-left corner",
        "top-right corner",
        "bottom-left corner",
        "bottom-right corner",
        "T-junction",
        "crossing",
    ],
)
def test_piece_is_chosen_from_the_neighbouring_walls(rows, cell, expected):
    assert autotile(walls_from(*rows))[cell] is expected


def test_long_horizontal_walls_alternate_the_two_middle_variants():
    tiles = autotile(walls_from("######"))

    assert [tiles[(column, 0)] for column in range(6)] == [
        P.HORIZONTAL_LEFT,
        P.HORIZONTAL_MIDDLE_ALTERNATE,
        P.HORIZONTAL_MIDDLE,
        P.HORIZONTAL_MIDDLE_ALTERNATE,
        P.HORIZONTAL_MIDDLE,
        P.HORIZONTAL_RIGHT,
    ]


def test_a_free_standing_vertical_wall_is_built_from_whole_top_bottom_pairs():
    rows = [".", "#", "#", "#", "#", "."]  # starts on an odd row: pairing must not depend on row parity

    tiles = autotile(walls_from(*rows))

    assert [tiles[(0, row)] for row in range(1, 5)] == [P.VERTICAL_TOP, P.VERTICAL_BOTTOM] * 2


def test_vertical_wall_below_a_corner_starts_a_new_pair():
    tiles = autotile(walls_from("##", "#.", "#.", "#.", "#."))

    assert [tiles[(0, row)] for row in range(5)] == [
        P.CORNER_TOP_LEFT,
        P.VERTICAL_TOP,
        P.VERTICAL_BOTTOM,
        P.VERTICAL_TOP,
        P.VERTICAL_BOTTOM,
    ]


def test_a_closed_box_gets_four_corners_and_straight_sides():
    rows = ["####", "#..#", "####"]

    pieces = pieces_as_rows(autotile(walls_from(*rows)), rows)

    assert pieces == [
        [P.CORNER_TOP_LEFT, P.HORIZONTAL_MIDDLE_ALTERNATE, P.HORIZONTAL_MIDDLE, P.CORNER_TOP_RIGHT],
        [P.VERTICAL_TOP, None, None, P.VERTICAL_TOP],
        [P.CORNER_BOTTOM_LEFT, P.HORIZONTAL_MIDDLE_ALTERNATE, P.HORIZONTAL_MIDDLE, P.CORNER_BOTTOM_RIGHT],
    ]


def test_every_piece_has_a_source_rectangle_inside_the_sheet():
    sheet = pygame.Rect((0, 0), SHEET_SIZE)

    assert set(WALL_PIECE_SOURCE_RECTS) == set(WallPiece)
    assert all(sheet.contains(pygame.Rect(rect)) for rect in WALL_PIECE_SOURCE_RECTS.values())


def test_pieces_are_cut_once_and_stretched_to_exactly_one_cell():
    sheet = pygame.Surface(SHEET_SIZE, pygame.SRCALPHA)

    pieces = cut_wall_pieces(sheet, tile_size=40)

    assert set(pieces) == set(WallPiece)
    assert {piece.get_size() for piece in pieces.values()} == {(40, 40)}
