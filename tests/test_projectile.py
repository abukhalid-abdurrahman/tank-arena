"""Projectiles in a real PhysicsSystem: flight, lifetime, ownership, hits and damage."""

import pytest
from pygame.math import Vector2

from combat.impact import ImpactKind
from combat.launch import LaunchRequest
from combat_fakes import (
    FakeResources,
    RecordingSpawn,
    make_target,
    make_wall,
    projectile_settings,
    shell_image,
)
from components.health_component import HealthComponent
from components.rigid_body_component import RigidBodyComponent
from game_objects.game_object import GameObject
from game_objects.game_object_collection import GameObjectCollection
from game_objects.projectile import Projectile
from game_objects.projectile_factory import ProjectileFactory
from physics.physics_system import PhysicsSystem

STEP = 1 / 120


class Arena:
    """A minimal world: a collection plus physics, advanced like the battle scene does."""

    def __init__(self, *objects):
        self.objects = GameObjectCollection()
        self.physics = PhysicsSystem(solver_iterations=4, restitution=0.0)
        self.impacts = []
        for game_object in objects:
            self.add(game_object)

    def add(self, game_object):
        self.objects.add(game_object)
        self.physics.add(game_object)
        return game_object

    def fire(self, position, direction=90.0, owner=None, **settings):
        return self.add(
            Projectile(
                position=position,
                direction_degrees=direction,
                settings=projectile_settings(**settings),
                image=shell_image(),
                owner=owner or GameObject(),
                on_impact=self.impacts.append,
            )
        )

    def run(self, seconds, step=STEP):
        for _ in range(round(seconds / step)):
            self.objects.fixed_update(step)
            self.physics.step(step)
            self.objects.update(step)


def test_projectile_flies_in_its_direction_at_its_speed():
    arena = Arena()
    shell = arena.fire((100, 100), direction=90, speed=200)

    arena.run(1.0)

    assert shell.transform.position.x == pytest.approx(300)
    assert shell.transform.position.y == pytest.approx(100)
    assert shell.transform.rotation == 90  # the sprite points along the flight path


@pytest.mark.parametrize("step", [1 / 60, 1 / 120, 1 / 240], ids=["60 Hz", "120 Hz", "240 Hz"])
def test_distance_travelled_does_not_depend_on_step_size(step):
    arena = Arena()
    shell = arena.fire((0, 500), direction=0, speed=300, lifetime=5.0)

    arena.run(1.0, step=step)

    assert shell.transform.position.y == pytest.approx(200)


def test_projectile_expires_after_its_lifetime_and_leaves_the_simulation():
    arena = Arena()
    shell = arena.fire((0, 0), lifetime=0.5)

    arena.run(0.49)
    assert not shell.is_destroyed

    arena.run(0.02)
    arena.physics.step(STEP)
    assert shell.is_destroyed
    assert shell not in arena.physics.objects
    assert shell not in list(arena.objects)
    assert arena.impacts == []  # expiring is not an impact


def test_projectile_remembers_its_owner():
    owner = GameObject()
    shell = Arena().fire((0, 0), owner=owner)

    assert shell.owner is owner


def test_hit_on_an_enemy_applies_damage_and_spends_the_projectile():
    enemy = make_target((200, 100))
    arena = Arena(enemy)
    shell = arena.fire((100, 100), damage=30, speed=300)

    arena.run(0.5)

    assert enemy.get_component(HealthComponent).current == 70
    assert shell.is_destroyed and shell not in arena.physics.objects
    (impact,) = arena.impacts
    assert impact.kind is ImpactKind.TARGET and impact.target is enemy and impact.damage_dealt == 30


def test_impact_is_reported_where_the_shell_struck():
    enemy = make_target((200, 100), size=(40, 40))
    arena = Arena(enemy)
    arena.fire((100, 100), speed=120)

    arena.run(1.0)

    (impact,) = arena.impacts
    # The enemy's left face is at x=180; the shell's nose crosses it first.
    assert impact.position.x == pytest.approx(180, abs=2)
    assert impact.position.y == pytest.approx(100, abs=1)


def test_projectile_passes_through_its_owner_without_damage():
    owner = make_target((100, 100))
    arena = Arena(owner)
    shell = arena.fire((100, 100), owner=owner, speed=200, lifetime=1.0)

    arena.run(0.5)

    assert owner.get_component(HealthComponent).current == 100
    assert not shell.is_destroyed
    assert arena.impacts == []


def test_projectile_does_not_push_what_it_hits():
    enemy = make_target((200, 100))
    arena = Arena(enemy)
    arena.fire((100, 100), speed=300)

    arena.run(0.5)

    assert enemy.get_component(RigidBodyComponent).velocity == Vector2()
    assert tuple(enemy.transform.position) == (200, 100)


def test_wall_stops_the_projectile_without_damage():
    wall = make_wall((200, 100))
    arena = Arena(wall)
    shell = arena.fire((100, 100), speed=300, lifetime=3.0)

    arena.run(1.0)

    assert shell.is_destroyed
    assert shell.transform.position.x < 200  # never got through
    (impact,) = arena.impacts
    assert impact.kind is ImpactKind.OBSTACLE and impact.target is wall and impact.damage_dealt == 0


def test_teammate_blocks_the_shot_but_takes_no_damage():
    owner = make_target((0, 100), team=1)
    teammate = make_target((200, 100), team=1)
    arena = Arena(owner, teammate)
    arena.fire((100, 100), owner=owner, speed=300)

    arena.run(0.5)

    assert teammate.get_component(HealthComponent).current == 100
    assert arena.impacts[0].kind is ImpactKind.OBSTACLE


def test_multiple_projectiles_are_handled_independently():
    first_enemy = make_target((200, 100))
    second_enemy = make_target((200, 300))
    arena = Arena(first_enemy, second_enemy)
    arena.fire((100, 100), damage=10, speed=300)
    arena.fire((100, 300), damage=25, speed=300)
    missing = arena.fire((100, 500), damage=99, speed=300, lifetime=3.0)

    arena.run(0.5)

    assert first_enemy.get_component(HealthComponent).current == 90
    assert second_enemy.get_component(HealthComponent).current == 75
    assert not missing.is_destroyed
    assert len(arena.impacts) == 2


def test_one_projectile_overlapping_two_targets_hits_only_one():
    first = make_target((200, 100))
    second = make_target((200, 100))
    arena = Arena(first, second)
    # Spawning inside both targets: the first contact spends the shell.
    arena.fire((200, 100), damage=10)

    arena.physics.step(STEP)

    healths = sorted(target.get_component(HealthComponent).current for target in (first, second))
    assert healths == [90, 100]
    assert len(arena.impacts) == 1


def test_factory_spawns_a_configured_projectile_and_shares_its_image():
    resources = FakeResources()
    spawn = RecordingSpawn()
    factory = ProjectileFactory(resources, spawn)
    owner = GameObject()
    request = LaunchRequest(Vector2(10, 20), 180.0, owner, projectile_settings(speed=150))

    factory.launch(request)
    factory.launch(request)

    first, second = spawn.spawned
    assert isinstance(first, Projectile) and first.owner is owner
    assert tuple(first.transform.position) == (10, 20) and first.transform.rotation == 180
    assert first.get_component(RigidBodyComponent).velocity.y == pytest.approx(150)
    assert resources.image_requests.count(request.projectile.sprite) == 1
