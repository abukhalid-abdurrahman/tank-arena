"""WeaponComponent with a fake launcher: when shots happen, from where, and what they cost."""

import pytest
from pygame.math import Vector2

from combat_fakes import RecordingLauncher
from components.ammunition_component import AmmunitionComponent
from components.weapon_component import WeaponComponent
from game_objects.game_object import GameObject
from input_system.actions import InputAction
from input_system.player_input import PlayerInput
from settings import AmmunitionSettings, OffsetSettings, WeaponSettings

STEP = 1 / 120
COOLDOWN = 0.5
SETTINGS = WeaponSettings(
    cooldown=COOLDOWN,
    muzzle_offset=OffsetSettings(x=0.0, y=-40.0),
    ammunition=AmmunitionSettings(maximum=10, initial=10),
)


class Shooter:
    def __init__(self, position=(100, 100), rotation=0.0, ammunition=10, settings=SETTINGS):
        self.input = PlayerInput(player_id=1)
        self.launcher = RecordingLauncher()
        self.object = GameObject(position=position, rotation=rotation)
        self.ammunition = self.object.add_component(AmmunitionComponent(maximum=10, initial=ammunition))
        self.weapon = self.object.add_component(WeaponComponent(self.input, settings, self.launcher))
        self.shots = []
        self.weapon.subscribe(self.shots.append)

    def hold_trigger(self, held=True):
        self.input.apply({InputAction.SHOOT: 1.0 if held else 0.0})
        return self

    def run(self, seconds, step=STEP):
        for _ in range(round(seconds / step)):
            self.object.fixed_update(step)
        return self

    @property
    def shot_count(self):
        return len(self.launcher.requests)


def test_pressing_shoot_fires_one_projectile_and_consumes_one_round():
    shooter = Shooter().hold_trigger().run(STEP)

    assert shooter.shot_count == 1
    assert shooter.ammunition.count == 9
    assert len(shooter.shots) == 1


def test_no_shot_without_the_shoot_action():
    shooter = Shooter().run(1.0)

    assert shooter.shot_count == 0 and shooter.ammunition.count == 10


def test_shooting_during_cooldown_is_rejected_without_spending_ammunition():
    shooter = Shooter()
    assert shooter.weapon.try_fire()

    assert not shooter.weapon.try_fire()

    assert shooter.shot_count == 1 and shooter.ammunition.count == 9
    assert len(shooter.shots) == 1


def test_shooting_with_empty_ammunition_is_rejected():
    shooter = Shooter(ammunition=0).hold_trigger().run(1.0)

    assert shooter.shot_count == 0
    assert shooter.shots == []


def test_disabled_weapon_does_not_fire():
    shooter = Shooter().hold_trigger()
    shooter.weapon.enabled = False

    shooter.run(1.0)

    assert shooter.shot_count == 0


@pytest.mark.parametrize("step", [1 / 30, 1 / 60, 1 / 120, 1 / 240], ids=["30 Hz", "60 Hz", "120 Hz", "240 Hz"])
def test_holding_shoot_fires_at_the_cooldown_rate_at_any_step_size(step):
    shooter = Shooter().hold_trigger().run(1.99, step=step)

    # Shots at 0.0, 0.5, 1.0 and 1.5 s: one per cooldown, not one per step.
    assert shooter.shot_count == 4


def test_holding_shoot_stops_when_ammunition_runs_out():
    shooter = Shooter(ammunition=2).hold_trigger().run(3.0)

    assert shooter.shot_count == 2 and shooter.ammunition.is_empty


def test_releasing_and_pressing_again_cannot_bypass_the_cooldown():
    shooter = Shooter().hold_trigger().run(STEP)

    for _ in range(10):
        shooter.hold_trigger(False).run(STEP)
        shooter.hold_trigger(True).run(STEP)

    assert shooter.shot_count == 1


@pytest.mark.parametrize(
    ("rotation", "expected_position"),
    [(0, (100, 60)), (90, (140, 100)), (225, (100 - 40 * 0.5 ** 0.5, 100 + 40 * 0.5 ** 0.5))],
    ids=["up", "right", "down-left"],
)
def test_projectile_starts_at_the_muzzle_and_points_where_the_shooter_faces(rotation, expected_position):
    shooter = Shooter(rotation=rotation).hold_trigger().run(STEP)

    (request,) = shooter.launcher.requests
    assert request.position.x == pytest.approx(expected_position[0])
    assert request.position.y == pytest.approx(expected_position[1])
    assert request.direction_degrees == rotation


def test_launch_request_names_the_owner_and_the_weapons_projectile():
    shooter = Shooter().hold_trigger().run(STEP)

    (request,) = shooter.launcher.requests
    assert request.owner is shooter.object
    assert request.projectile is SETTINGS.projectile


def test_direction_is_taken_at_the_moment_of_firing():
    shooter = Shooter(rotation=0)
    shooter.weapon.try_fire()
    shooter.object.transform.rotate(90)
    shooter.weapon.cooldown.tick(COOLDOWN)

    shooter.weapon.try_fire()

    assert [request.direction_degrees for request in shooter.launcher.requests] == [0, 90]
    assert shooter.launcher.requests[1].position == Vector2(140, 100)


def test_inactive_shooter_does_not_fire():
    shooter = Shooter().hold_trigger()
    shooter.object.set_active(False)

    shooter.run(1.0)

    assert shooter.shot_count == 0
