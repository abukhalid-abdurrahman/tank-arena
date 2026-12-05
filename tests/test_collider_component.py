import pytest
from pygame.math import Vector2

from components.collider_component import ColliderComponent
from game_objects.game_object import GameObject
from physics.collision_layers import CollisionLayer
from physics.shapes import RectangleShape
from physics_fixtures import make_body, make_obstacle


def test_offset_turns_with_the_object():
    game_object = GameObject(position=(100, 100), rotation=90)
    collider = game_object.add_component(
        ColliderComponent(RectangleShape(10, 10), CollisionLayer.TANK, (CollisionLayer.TANK,), offset=Vector2(0, -20))
    )

    # Offset "20 px ahead" (up at rotation 0) points right at rotation 90.
    assert tuple(round(value, 6) for value in collider.world_center()) == (120, 100)


def test_collider_ignores_transform_scale():
    game_object = GameObject(position=(0, 0), scale=(3, 3))
    collider = game_object.add_component(
        ColliderComponent(RectangleShape(10, 20), CollisionLayer.TANK, (CollisionLayer.TANK,))
    )

    bounds = collider.world_bounds()
    assert (bounds.right - bounds.left, bounds.bottom - bounds.top) == (10, 20)


def test_object_without_rigid_body_is_static():
    assert make_obstacle((0, 0)).get_component(ColliderComponent).is_static
    assert not make_body((0, 0)).get_component(ColliderComponent).is_static


@pytest.mark.parametrize(
    ("first_mask", "second_mask", "expected"),
    [
        pytest.param((CollisionLayer.OBSTACLE,), (CollisionLayer.TANK,), True, id="both want each other"),
        pytest.param((CollisionLayer.OBSTACLE,), (CollisionLayer.PROJECTILE,), False, id="one-sided interest"),
        pytest.param((), (), False, id="masks empty"),
    ],
)
def test_layers_must_match_both_ways(first_mask, second_mask, expected):
    tank = make_body((0, 0), layer=CollisionLayer.TANK, mask=first_mask)
    wall = make_obstacle((0, 0), layer=CollisionLayer.OBSTACLE, mask=second_mask)

    assert tank.get_component(ColliderComponent).interacts_with(wall.get_component(ColliderComponent)) is expected
