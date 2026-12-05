import pytest
from pygame.math import Vector2

from combat.muzzle import muzzle_pose
from game_objects.game_object import GameObject

MUZZLE_OFFSET = Vector2(0, -40)  # 40 px in front of the center when facing up


@pytest.mark.parametrize(
    ("rotation", "expected_position", "expected_direction"),
    [
        pytest.param(0, (100, 60), (0, -1), id="facing up"),
        pytest.param(90, (140, 100), (1, 0), id="facing right"),
        pytest.param(180, (100, 140), (0, 1), id="facing down"),
        pytest.param(270, (60, 100), (-1, 0), id="facing left"),
    ],
)
def test_muzzle_follows_the_shooters_rotation(rotation, expected_position, expected_direction):
    shooter = GameObject(position=(100, 100), rotation=rotation)

    pose = muzzle_pose(shooter.transform, MUZZLE_OFFSET)

    assert tuple(round(value, 6) for value in pose.position) == expected_position
    assert tuple(round(value, 6) for value in pose.direction) == expected_direction
    assert pose.direction_degrees == rotation


def test_sideways_offset_turns_with_the_shooter():
    shooter = GameObject(position=(0, 0), rotation=90)

    pose = muzzle_pose(shooter.transform, Vector2(10, -40))

    # Facing right, "10 px to the right" of the barrel points down.
    assert tuple(round(value, 6) for value in pose.position) == (40, 10)
