"""Depth sorting: layers first, then where each object stands on the ground (Y-sorting)."""

import pygame
import pytest
from pygame.math import Vector2

from arena.walls import WallSegment
from components.collider_component import ColliderComponent
from components.component import Component
from game_objects.draw_order import depth_of, in_draw_order
from game_objects.game_object import GameObject, RenderLayer
from game_objects.game_object_collection import GameObjectCollection
from physics.collision_layers import CollisionLayer
from physics.shapes import RectangleShape

WALL_IMAGE = pygame.Surface((120, 40), pygame.SRCALPHA)


def solid(position, size=(40, 60), rotation=0.0, **kwargs):
    """Something with a collider, like a tank or a crate."""
    game_object = GameObject(position=position, rotation=rotation, **kwargs)
    game_object.add_component(ColliderComponent(RectangleShape(*size), CollisionLayer.TANK, ()))
    return game_object


def wall_row(bottom_y):
    return WallSegment(WALL_IMAGE, Vector2(300, bottom_y))


def test_depth_is_the_bottom_of_the_collider_not_the_center():
    assert depth_of(solid((100, 100), size=(40, 60))) == 130


def test_depth_follows_the_rotated_footprint():
    # A 40x60 box turned 90 degrees is 60 wide and 40 tall.
    assert depth_of(solid((100, 100), size=(40, 60), rotation=90)) == pytest.approx(120)


def test_depth_of_a_wall_row_is_where_it_meets_the_ground():
    assert depth_of(wall_row(bottom_y=240)) == 240


def test_depth_without_a_collider_is_the_position():
    assert depth_of(GameObject(position=(5, 77))) == 77


def test_a_tank_behind_a_wall_is_drawn_first_and_a_tank_in_front_of_it_last():
    tank_behind = solid((300, 170))  # bottom at 200: north of the wall
    wall = wall_row(bottom_y=240)
    tank_in_front = solid((300, 250))  # bottom at 280: south of the wall

    assert in_draw_order([tank_in_front, wall, tank_behind]) == [tank_behind, wall, tank_in_front]


def test_the_order_changes_as_a_tank_drives_past_a_wall():
    tank, wall = solid((300, 170)), wall_row(bottom_y=240)
    assert in_draw_order([wall, tank]) == [tank, wall]

    tank.transform.translate(Vector2(0, 100))

    assert in_draw_order([wall, tank]) == [wall, tank]


def test_layers_win_over_depth():
    explosion = GameObject(position=(0, 0), render_layer=RenderLayer.EFFECTS)  # highest on screen...
    tank = solid((0, 500))
    pickup = solid((0, 900), render_layer=RenderLayer.GROUND_DECORATIONS)  # ...lowest on screen

    assert in_draw_order([explosion, tank, pickup]) == [pickup, tank, explosion]


def test_objects_at_the_same_depth_keep_the_order_they_were_added():
    first, second, third = solid((0, 100)), solid((50, 100)), solid((100, 100))

    assert in_draw_order([second, third, first]) == [second, third, first]


def test_sorting_never_moves_anything():
    objects = [solid((10, 300)), wall_row(100), solid((20, 50), rotation=33)]
    before = [(Vector2(item.transform.position), item.transform.rotation) for item in objects]

    in_draw_order(objects)

    assert [(item.transform.position, item.transform.rotation) for item in objects] == before


class Recorder(Component):
    def __init__(self, name, log):
        super().__init__()
        self._name, self._log = name, log

    def render(self, surface):
        self._log.append(self._name)

    def render_overlay(self, surface):
        self._log.append(self._name + " overlay")


def test_collection_draws_in_depth_order_then_all_overlays():
    log = []
    collection = GameObjectCollection()
    for name, position in (("front", (0, 400)), ("back", (0, 100))):
        collection.add(solid(position)).add_component(Recorder(name, log))

    collection.render(pygame.Surface((10, 10)))

    assert log == ["back", "front", "back overlay", "front overlay"]


def test_a_single_object_can_override_its_class_layer():
    assert GameObject().render_layer is RenderLayer.WORLD
    assert GameObject(render_layer=RenderLayer.EFFECTS).render_layer is RenderLayer.EFFECTS
