import pytest
from pygame.math import Vector2

from components.rigid_body_component import RigidBodyComponent
from game_objects.game_object import GameObject


@pytest.mark.parametrize(("mass", "inverse_mass"), [(1.0, 1.0), (4.0, 0.25)])
def test_inverse_mass(mass, inverse_mass):
    assert RigidBodyComponent(mass).inverse_mass == inverse_mass


@pytest.mark.parametrize("mass", [0.0, -1.0])
def test_mass_must_be_positive(mass):
    with pytest.raises(ValueError, match="Mass must be positive"):
        RigidBodyComponent(mass)


def test_deactivating_the_object_drops_its_momentum():
    game_object = GameObject()
    body = game_object.add_component(RigidBodyComponent(1.0))
    body.velocity = Vector2(30, 40)
    body.angular_velocity = 90

    game_object.set_active(False)

    assert body.speed == 0 and body.angular_velocity == 0
