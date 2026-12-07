"""Pixel-mask colliders: building masks from alpha, broad + narrow phase, rotation cache, physics integration."""

import pygame
import pytest
from pygame.math import Vector2

from components.collider_component import ColliderComponent
from game_objects.game_object import GameObject
from physics.collision_layers import CollisionLayer
from physics.mask_collision import detect_mask_collision, mask_contact_point
from physics.narrow_phase import detect_collision, estimate_contact_point
from physics.shapes import MaskShape, PlacedShape, RectangleShape
from physics_fixtures import EVERYTHING, collider_of, make_body, make_physics, velocity_of

STEP = 1 / 120


def disc_surface(diameter, alpha=255):
    surface = pygame.Surface((diameter, diameter), pygame.SRCALPHA)
    pygame.draw.circle(surface, (90, 90, 90, alpha), (diameter // 2, diameter // 2), diameter // 2)
    return surface


def disc(diameter=40):
    """A round shape: its bounding box has empty corners, unlike a rectangle's."""
    return MaskShape.from_surface(disc_surface(diameter), alpha_threshold=127)


def l_shape():
    """An L: a 40x10 bar on top and a 10x40 bar down the left side, in a 40x40 box."""
    surface = pygame.Surface((40, 40), pygame.SRCALPHA)
    surface.fill((255, 255, 255, 255), pygame.Rect(0, 0, 40, 10))
    surface.fill((255, 255, 255, 255), pygame.Rect(0, 0, 10, 40))
    return MaskShape.from_surface(surface, alpha_threshold=127)


def placed(shape, x, y, rotation=0.0):
    return PlacedShape(shape, Vector2(x, y), rotation)


def make_rock(position, shape=None):
    rock = GameObject(position=position)
    rock.add_component(ColliderComponent(shape or disc(), CollisionLayer.OBSTACLE, EVERYTHING))
    return rock


# --- Building a mask -------------------------------------------------------------


@pytest.mark.parametrize(
    "alpha, threshold, expected_pixels",
    [(200, 127, 16), (100, 127, 0), (100, 50, 16), (127, 127, 0)],
    ids=["opaque kept", "soft edge left out", "lower threshold keeps it", "threshold is exclusive"],
)
def test_mask_keeps_pixels_above_the_alpha_threshold(alpha, threshold, expected_pixels):
    surface = pygame.Surface((4, 4), pygame.SRCALPHA)
    surface.fill((255, 255, 255, alpha))

    assert MaskShape.from_surface(surface, threshold).pixel_count == expected_pixels


def test_broad_phase_polygon_is_the_masks_bounding_rectangle():
    shape = disc(40)

    corners = shape.world_polygon(Vector2(100, 100), 0)

    assert [tuple(corner) for corner in corners] == [(80, 80), (120, 80), (120, 120), (80, 120)]


# --- Narrow phase ------------------------------------------------------------------


def test_a_box_in_the_empty_corner_of_a_round_mask_does_not_collide():
    # The boxes overlap (the corner of the disc's bounding box), the pixels do not.
    rock, box = placed(disc(40), 100, 100), placed(RectangleShape(10, 10), 79, 79)

    assert detect_collision(rock, box) is None


def test_two_rectangles_still_use_exact_sat():
    first, second = placed(RectangleShape(20, 20), 0, 0), placed(RectangleShape(20, 20), 15, 0)

    contact = detect_collision(first, second)

    assert contact.depth == pytest.approx(5.0)
    assert contact.normal == Vector2(1, 0)


@pytest.mark.parametrize(
    "box_center, expected_direction",
    [((100, 75), Vector2(0, -1)), ((100, 125), Vector2(0, 1)), ((75, 100), Vector2(-1, 0)), ((125, 100), Vector2(1, 0))],
    ids=["above", "below", "left", "right"],
)
def test_normal_points_from_the_mask_toward_the_box_that_overlaps_it(box_center, expected_direction):
    contact = detect_collision(placed(disc(40), 100, 100), placed(RectangleShape(20, 20), *box_center))

    assert contact is not None
    assert contact.normal.dot(expected_direction) > 0.9


def test_moving_the_second_shape_by_normal_times_depth_separates_them():
    rock = placed(disc(40), 100, 100)
    box = placed(RectangleShape(20, 20), 100, 78)

    contact = detect_collision(rock, box)
    moved = placed(box.shape, *(box.center + contact.normal * contact.depth))

    assert contact.depth >= 1
    assert detect_collision(rock, moved) is None


def test_contact_point_lies_inside_the_overlapping_pixels():
    rock = placed(disc(40), 100, 100)
    box = placed(RectangleShape(20, 20), 100, 75)

    point = estimate_contact_point(rock, box)

    assert 95 <= point.x <= 105 and 80 <= point.y <= 86


def test_masks_that_do_not_touch_have_no_contact_and_no_contact_point():
    first, second = placed(disc(20), 0, 0).mask(), placed(disc(20), 50, 0).mask()

    assert detect_mask_collision(first, second) is None
    assert mask_contact_point(first, second) is None


def test_identical_masks_on_top_of_each_other_are_still_pushed_apart():
    rock = placed(disc(20), 50, 50)

    contact = detect_collision(rock, rock)

    assert contact is not None and contact.normal.length() == pytest.approx(1.0) and contact.depth > 0


# --- Rotation -------------------------------------------------------------------------


@pytest.mark.parametrize(
    "rotation, occupied_corners",
    [
        (0, {"top-left", "top-right", "bottom-left"}),
        # Turned clockwise, the left bar becomes the top bar and the top bar the right one.
        (90, {"top-left", "top-right", "bottom-right"}),
        (180, {"top-right", "bottom-left", "bottom-right"}),
    ],
)
def test_the_mask_follows_rotation(rotation, occupied_corners):
    corners = {"top-left": (84, 84), "top-right": (116, 84), "bottom-left": (84, 116), "bottom-right": (116, 116)}
    shape = placed(l_shape(), 100, 100, rotation)

    touched = {
        name for name, (x, y) in corners.items() if detect_collision(shape, placed(RectangleShape(6, 6), x, y))
    }

    assert touched == occupied_corners


def test_rotated_masks_are_built_once_per_degree_and_reused():
    shape = l_shape()

    for rotation in (0, 90, 90.2, 89.8, 450, 180):
        shape.world_mask(Vector2(), rotation)

    assert shape.cached_rotations == 2  # 90 (also 89.8, 90.2 and 450) and 180; 0 is the original


# --- Inside the PhysicsSystem -------------------------------------------------------------


def test_a_tank_driving_into_a_rock_is_stopped_by_its_pixels():
    rock = make_rock((200, 100))
    tank = make_body((140, 100), size=(20, 20), velocity=(120, 0))
    physics = make_physics(rock, tank)

    for _ in range(120):
        physics.step(STEP)

    # The disc's left edge is at x=180; the 20-wide box stops against it, give or take a pixel.
    assert collider_of(tank).world_bounds().right == pytest.approx(180, abs=1.5)
    assert rock.transform.position == Vector2(200, 100)  # static: never moved


def test_a_tank_glancing_off_a_round_rock_slides_around_it():
    rock = make_rock((200, 100))
    # Aimed so the box's lower front corner meets the upper-left of the disc.
    tank = make_body((140, 74), size=(20, 20), velocity=(120, 0))
    physics = make_physics(rock, tank)

    for _ in range(240):
        physics.step(STEP)

    assert tank.transform.position.x > 200  # it got past the rock instead of sticking to it
    assert velocity_of(tank).x > 0


def test_bodies_overlapping_only_the_empty_corner_of_the_bounding_box_are_left_alone():
    rock = make_rock((200, 100))
    tank = make_body((178, 78), size=(10, 10))
    physics = make_physics(rock, tank)

    physics.step(STEP)

    assert physics.collisions == ()
    assert tank.transform.position == Vector2(178, 78)


def test_overlap_query_answers_with_pixel_precision():
    rock = make_rock((200, 100))
    physics = make_physics(rock)
    probe = RectangleShape(10, 10)

    assert physics.overlapping(probe, Vector2(178, 78), CollisionLayer.OBSTACLE) == ()
    assert physics.overlapping(probe, Vector2(200, 100), CollisionLayer.OBSTACLE) == (rock,)
