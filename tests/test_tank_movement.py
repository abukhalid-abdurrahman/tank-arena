"""TankMovementComponent: input axes -> velocity with inertia. No devices, sprites or collisions involved."""

import pytest

from components.rigid_body_component import RigidBodyComponent
from components.tank_movement_component import TankMovementComponent
from game_objects.game_object import GameObject
from input_system.actions import InputAction
from input_system.player_input import PlayerInput
from settings import TankMovementSettings
from status.status_effect import Stat

STEP = 1 / 120
SETTINGS = TankMovementSettings(
    forward_acceleration=200,
    reverse_acceleration=100,
    max_forward_speed=200,
    max_reverse_speed=100,
    brake_deceleration=400,
    coast_deceleration=300,
    angular_acceleration=360,
    max_angular_velocity=90,
    angular_deceleration=720,
)


class Driver:
    """A movable object with a PlayerInput we can steer directly, like a test harness for a car."""

    def __init__(self, rotation=0.0, settings=SETTINGS, stats=None):
        self.input = PlayerInput(player_id=1)
        self.object = GameObject(position=(0, 0), rotation=rotation)
        self.body = self.object.add_component(RigidBodyComponent(mass=1.0))
        self.movement = self.object.add_component(TankMovementComponent(self.input, settings, stats))

    def hold(self, move=0.0, rotate=0.0):
        self.input.apply({InputAction.MOVE: move, InputAction.ROTATE: rotate})
        return self

    def drive(self, seconds, step=STEP):
        """Run movement, then integrate velocity like PhysicsSystem does (no collisions involved)."""
        transform = self.object.transform
        for _ in range(round(seconds / step)):
            self.object.fixed_update(step)
            transform.rotate(self.body.angular_velocity * step)
            transform.translate(self.body.velocity * step)
        return self

    @property
    def speed(self):
        return self.movement.forward_speed

    @property
    def turn_rate(self):
        return self.body.angular_velocity


def test_stationary_without_input():
    driver = Driver().drive(1.0)

    assert driver.speed == 0 and driver.turn_rate == 0
    assert tuple(driver.object.transform.position) == (0, 0)


def test_accelerates_gradually_instead_of_jumping_to_max():
    driver = Driver().hold(move=1).drive(0.5)

    assert driver.speed == pytest.approx(100)  # 200 px/s^2 for half a second


def test_reaches_and_holds_a_stable_max_forward_speed():
    driver = Driver().hold(move=1).drive(1.0)
    driver.drive(2.0)

    assert driver.speed == pytest.approx(SETTINGS.max_forward_speed)


def test_reverse_uses_its_own_acceleration_and_max_speed():
    driver = Driver().hold(move=-1).drive(0.5)
    assert driver.speed == pytest.approx(-50)

    driver.drive(2.0)
    assert driver.speed == pytest.approx(-SETTINGS.max_reverse_speed)


def test_moves_along_its_facing_direction():
    driver = Driver(rotation=90).hold(move=1).drive(2.0)

    # Facing right (90 degrees clockwise from up).
    assert driver.object.transform.position.x > 0
    assert driver.object.transform.position.y == pytest.approx(0, abs=1e-6)


def test_releasing_input_coasts_to_a_stop():
    driver = Driver().hold(move=1).drive(1.0)  # 200 px/s

    driver.hold().drive(1 / 3)
    assert driver.speed == pytest.approx(100)  # 300 px/s^2 coasting

    driver.drive(1.0)
    assert driver.speed == 0


def test_forward_to_reverse_brakes_through_zero_first():
    driver = Driver().hold(move=1).drive(1.0)  # 200 px/s forward
    driver.hold(move=-1)

    speeds = []
    for _ in range(round(1.0 / STEP)):
        driver.drive(STEP)
        speeds.append(driver.speed)

    # Braking at 400 px/s^2 needs exactly 0.5 s, then reverse begins.
    stop_index = speeds.index(0.0)
    assert stop_index == pytest.approx(0.5 / STEP, abs=1)
    assert all(speed > 0 for speed in speeds[:stop_index])
    assert all(speed < 0 for speed in speeds[stop_index + 1:])


def test_reverse_to_forward_brakes_through_zero_first():
    driver = Driver().hold(move=-1).drive(1.0)  # -100 px/s

    driver.hold(move=1).drive(0.25 - STEP / 2)
    assert driver.speed == pytest.approx(0, abs=4)  # brake 400 px/s^2: about 0.25 s to stop
    assert driver.speed <= 0

    driver.drive(0.5)
    assert driver.speed > 0


def test_partial_input_settles_at_a_lower_speed_by_coasting_down():
    driver = Driver().hold(move=1).drive(1.0)  # 200 px/s

    driver.hold(move=0.5).drive(1.0)

    assert driver.speed == pytest.approx(100)


@pytest.mark.parametrize("step", [1 / 30, 1 / 60, 1 / 120, 1 / 240], ids=["30 Hz", "60 Hz", "120 Hz", "240 Hz"])
def test_distance_travelled_does_not_depend_on_step_size(step):
    driver = Driver().hold(move=1).drive(2.0, step=step)

    # 1 s accelerating (100 px) + 1 s at 200 px/s (200 px), within one step of rounding.
    assert -driver.object.transform.position.y == pytest.approx(300, abs=200 * step)


def test_rotation_accelerates_then_holds_max_angular_velocity():
    driver = Driver().hold(rotate=1).drive(0.125)
    assert driver.turn_rate == pytest.approx(45)

    driver.drive(1.0)
    assert driver.turn_rate == pytest.approx(SETTINGS.max_angular_velocity)


def test_rotation_decelerates_to_zero_on_release():
    driver = Driver().hold(rotate=-1).drive(1.0)
    assert driver.turn_rate == pytest.approx(-90)

    driver.hold().drive(1 / 24)
    assert driver.turn_rate == pytest.approx(-60)  # 720 deg/s^2 for 1/24 s

    driver.drive(0.5)
    assert driver.turn_rate == 0


def test_reversing_the_turn_spins_down_through_zero():
    driver = Driver().hold(rotate=1).drive(1.0)
    driver.hold(rotate=-1)

    rates = []
    for _ in range(round(0.5 / STEP)):
        driver.drive(STEP)
        rates.append(driver.turn_rate)

    first_negative = next(index for index, rate in enumerate(rates) if rate < 0)
    assert rates[first_negative - 1] == 0
    assert all(rate > 0 for rate in rates[: first_negative - 1])


def test_rotates_in_place_while_stationary():
    driver = Driver().hold(rotate=1).drive(2.0)

    assert driver.object.transform.rotation > 0
    assert tuple(driver.object.transform.position) == (0, 0)


def test_moves_and_rotates_at_the_same_time():
    driver = Driver().hold(move=1, rotate=1).drive(1.0)

    position = driver.object.transform.position
    assert driver.object.transform.rotation > 0
    assert position.x > 0 and position.y < 0  # curving right while heading up
    # After a movement update the velocity follows the facing: tracks don't drift sideways.
    driver.object.fixed_update(STEP)
    assert driver.body.velocity.normalize().dot(driver.object.transform.forward) == pytest.approx(1)


def test_speed_lost_in_a_collision_is_not_remembered():
    driver = Driver().hold(move=1).drive(1.0)

    driver.body.stop()  # what a collision with a wall would do
    driver.drive(STEP)

    assert driver.speed == pytest.approx(SETTINGS.forward_acceleration * STEP)



def test_disabled_driver_ignores_input_and_coasts_to_a_stop():
    driver = Driver().hold(move=1).drive(1.0)

    driver.movement.enabled = False
    driver.drive(1 / 3)

    assert driver.speed == pytest.approx(100)  # coasting, exactly as if the input were released
    driver.drive(1.0)
    assert driver.speed == 0


def test_disabled_driver_does_not_start_turning():
    driver = Driver()
    driver.movement.enabled = False

    driver.hold(move=1, rotate=1).drive(0.5)

    assert (driver.speed, driver.turn_rate) == (0, 0)


class SpeedStats:
    def __init__(self, multiplier):
        self.value = multiplier

    def multiplier(self, stat):
        return self.value if stat is Stat.MOVEMENT_SPEED else 1.0


def test_speed_multiplier_raises_the_effective_top_speed_without_touching_the_settings():
    driver = Driver(stats=SpeedStats(1.5))

    driver.hold(move=1).drive(3.0)

    assert driver.speed == pytest.approx(300)  # 200 px/s x 1.5
    assert SETTINGS.max_forward_speed == 200


def test_when_the_boost_ends_the_tank_coasts_back_to_its_normal_top_speed():
    stats = SpeedStats(1.5)
    driver = Driver(stats=stats)
    driver.hold(move=1).drive(3.0)

    stats.value = 1.0
    driver.drive(1 / 6)
    assert 200 < driver.speed < 300  # slowing down gradually, not snapping back

    driver.drive(1.0)
    assert driver.speed == pytest.approx(200)
