"""Turning wall cells into as few collision rectangles as possible, and into drawable runs."""

from dataclasses import dataclass
from typing import AbstractSet, Dict, List, Tuple

Cell = Tuple[int, int]  # (column, row)


@dataclass(frozen=True)
class CellRect:
    """A rectangle of whole cells: top-left cell plus size in cells."""

    column: int
    row: int
    columns: int
    rows: int

    @property
    def cells(self) -> List[Cell]:
        return [
            (column, row)
            for row in range(self.row, self.row + self.rows)
            for column in range(self.column, self.column + self.columns)
        ]


def horizontal_runs(cells: AbstractSet[Cell]) -> List[CellRect]:
    """Maximal left-to-right runs of adjacent cells, one row high, ordered top to bottom."""
    runs: List[CellRect] = []
    for column, row in sorted(cells, key=lambda cell: (cell[1], cell[0])):
        previous = runs[-1] if runs else None
        if previous is not None and previous.row == row and previous.column + previous.columns == column:
            runs[-1] = CellRect(previous.column, row, previous.columns + 1, 1)
        else:
            runs.append(CellRect(column, row, 1, 1))
    return runs


def merge_into_rectangles(cells: AbstractSet[Cell]) -> List[CellRect]:
    """Cover exactly ``cells`` with non-overlapping rectangles, greedily merged.

    Why merge: one collider per wall cell would mean hundreds of colliders,
    and a tank sliding along a wall would cross a seam between two boxes
    every cell. Seams can catch a corner of the hull and make a smooth
    slide stutter. Merged, a straight wall is one long box.

    The greedy algorithm, in two passes:

    1. merge each row into horizontal runs,
    2. stack a run onto the rectangle directly above it when both span
       exactly the same columns.

    This is not always the *minimum* number of rectangles (that problem is
    much harder), but for walls built from straight segments it gives one
    rectangle per segment, in linear time.
    """
    open_rectangles: Dict[Tuple[int, int], CellRect] = {}  # (column, columns) -> rectangle reaching the previous row
    finished: List[CellRect] = []
    for run in horizontal_runs(cells):
        key = (run.column, run.columns)
        above = open_rectangles.get(key)
        if above is not None and above.row + above.rows == run.row:
            open_rectangles[key] = CellRect(above.column, above.row, above.columns, above.rows + 1)
            continue
        if above is not None:
            finished.append(above)
        open_rectangles[key] = run
    return sorted(finished + list(open_rectangles.values()), key=lambda rect: (rect.row, rect.column))
