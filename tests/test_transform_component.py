import pytest
from pygame.math import Vector2

from components.transform_component import TransformComponent


@pytest.mark.parametrize(
    ("degrees", "expected"),
    [(0, 0), (90, 90), (360, 0), (370, 10), (-90, 270), (720.5, 0.5)],
)
def test_rotation_is_normalized_to_one_turn(degrees, expected):
    assert TransformComponent(rotation=degrees).rotation == pytest.approx(expected)


@pytest.mark.parametrize(
    ("rotation", "expected_forward"),
    [(0, (0, -1)), (90, (1, 0)), (180, (0, 1)), (270, (-1, 0))],
    ids=["up", "right", "down", "left"],
)
def test_forward_follows_clockwise_compass_convention(rotation, expected_forward):
    forward = TransformComponent(rotation=rotation).forward

    assert forward.x == pytest.approx(expected_forward[0], abs=1e-9)
    assert forward.y == pytest.approx(expected_forward[1], abs=1e-9)


def test_translate_moves_position_by_offset():
    transform = TransformComponent(position=(10, 20))

    transform.translate((5, -3))

    assert transform.position == Vector2(15, 17)


def test_rotate_turns_relative_to_current_rotation():
    transform = TransformComponent(rotation=350)

    transform.rotate(20)

    assert transform.rotation == pytest.approx(10)


def test_scale_supports_independent_axes():
    assert TransformComponent(scale=(2, 0.5)).scale == Vector2(2, 0.5)


@pytest.mark.parametrize("scale", [(0, 1), (1, -1)], ids=["zero x", "negative y"])
def test_non_positive_scale_is_rejected(scale):
    with pytest.raises(ValueError, match="positive"):
        TransformComponent(scale=scale)


def test_transforms_never_share_a_position_vector():
    spawn_point = Vector2(100, 100)
    first = TransformComponent(position=spawn_point)
    second = TransformComponent(position=spawn_point)

    first.translate((50, 0))

    assert second.position == Vector2(100, 100)
    assert spawn_point == Vector2(100, 100)
