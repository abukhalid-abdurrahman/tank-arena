"""Wall cells -> merged collision rectangles and per-row drawable runs."""

import pytest

from arena.wall_geometry import CellRect, horizontal_runs, merge_into_rectangles
from test_wall_tiles import walls_from


def covered_cells(rectangles):
    cells = [cell for rect in rectangles for cell in rect.cells]
    assert len(cells) == len(set(cells)), "rectangles overlap"
    return set(cells)


@pytest.mark.parametrize(
    "rows, expected",
    [
        (["#####"], [CellRect(0, 0, 5, 1)]),
        (["#", "#", "#"], [CellRect(0, 0, 1, 3)]),
        (["##", "##"], [CellRect(0, 0, 2, 2)]),
        (["#..#"], [CellRect(0, 0, 1, 1), CellRect(3, 0, 1, 1)]),
        (["###", "#..", "#.."], [CellRect(0, 0, 3, 1), CellRect(0, 1, 1, 2)]),
        (
            ["####", "#..#", "####"],
            [CellRect(0, 0, 4, 1), CellRect(0, 1, 1, 1), CellRect(3, 1, 1, 1), CellRect(0, 2, 4, 1)],
        ),
        (["#.", "#.", "..", "#."], [CellRect(0, 0, 1, 2), CellRect(0, 3, 1, 1)]),
    ],
    ids=["horizontal wall", "vertical wall", "solid block", "separate cells", "L shape", "closed box", "gap in a column"],
)
def test_walls_merge_into_one_rectangle_per_straight_segment(rows, expected):
    assert merge_into_rectangles(walls_from(*rows)) == expected


def test_merged_rectangles_cover_every_wall_cell_exactly_once():
    walls = walls_from(
        "##########",
        "#....#...#",
        "#.##.#.#.#",
        "#.##...#.#",
        "#....###.#",
        "##########",
    )

    assert covered_cells(merge_into_rectangles(walls)) == walls


def test_far_fewer_colliders_than_wall_cells_for_a_bordered_arena():
    walls = walls_from("#" * 32, *(["#" + "." * 30 + "#"] * 16), "#" * 32)

    assert len(merge_into_rectangles(walls)) == 4  # top, bottom, and the two sides, out of 96 cells


def test_horizontal_runs_split_rows_at_gaps():
    assert horizontal_runs(walls_from("##.###", "...#..")) == [
        CellRect(0, 0, 2, 1),
        CellRect(3, 0, 3, 1),
        CellRect(3, 1, 1, 1),
    ]


def test_no_walls_give_no_rectangles():
    assert merge_into_rectangles(set()) == [] and horizontal_runs(set()) == []
