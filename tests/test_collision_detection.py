"""SAT detection on rectangles: pure math, no GameObjects."""

import pytest
from pygame.math import Vector2

from physics.collision_detection import Bounds, detect_polygon_collision
from physics.shapes import RectangleShape

SQUARE = RectangleShape(20, 20)


def square_at(x, y, rotation=0.0):
    return SQUARE.world_polygon(Vector2(x, y), rotation)


def test_rectangle_corners_follow_rotation():
    corners = RectangleShape(20, 10).world_polygon(Vector2(0, 0), 90)

    # Rotated a quarter turn, the 20-wide box becomes 20 tall.
    xs = sorted(round(corner.x, 6) for corner in corners)
    ys = sorted(round(corner.y, 6) for corner in corners)
    assert (xs[0], xs[-1], ys[0], ys[-1]) == (-5, 5, -10, 10)


@pytest.mark.parametrize(
    ("second", "expected_normal", "expected_depth"),
    [
        pytest.param((15, 0), (1, 0), 5, id="overlap to the right"),
        pytest.param((-18, 0), (-1, 0), 2, id="overlap to the left"),
        pytest.param((0, 12), (0, 1), 8, id="overlap below"),
        pytest.param((3, -16), (0, -1), 4, id="shallowest axis wins"),
    ],
)
def test_overlap_reports_normal_from_first_to_second_and_depth(second, expected_normal, expected_depth):
    contact = detect_polygon_collision(square_at(0, 0), square_at(*second))

    assert contact is not None
    assert tuple(round(value, 6) for value in contact.normal) == expected_normal
    assert contact.depth == pytest.approx(expected_depth)


@pytest.mark.parametrize(
    "second",
    [pytest.param((25, 0), id="apart"), pytest.param((20, 0), id="touching edges"), pytest.param((20, 20), id="touching corners")],
)
def test_separated_or_touching_shapes_do_not_collide(second):
    assert detect_polygon_collision(square_at(0, 0), square_at(*second)) is None


def test_rotated_box_is_tested_by_its_true_shape_not_its_bounding_box():
    # A diamond (square rotated 45 degrees) reaches ~14.1 px along the axes
    # but only 10 px along the diagonal. Its bounding box would overlap the
    # second square's corner region; the real shape does not.
    diamond = square_at(0, 0, rotation=45)
    near_corner = square_at(19, 19)

    assert detect_polygon_collision(diamond, near_corner) is None


def test_rotated_box_overlapping_along_its_reach_is_detected():
    diamond = square_at(0, 0, rotation=45)

    contact = detect_polygon_collision(diamond, square_at(22, 0))

    assert contact is not None and contact.depth == pytest.approx(10 * 2 ** 0.5 + 10 - 22)


@pytest.mark.parametrize(
    ("second", "overlaps"),
    [((5, 5, 15, 15), True), ((10, 0, 20, 10), False), ((11, 0, 20, 10), False)],
    ids=["overlapping", "touching", "apart"],
)
def test_bounding_box_overlap(second, overlaps):
    assert Bounds(0, 0, 10, 10).overlaps(Bounds(*second)) is overlaps
