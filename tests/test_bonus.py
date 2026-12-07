"""A bonus in the world: trigger pickup, collected exactly once, or expired after its lifetime."""

import pygame
import pytest
from pygame.math import Vector2

from bonus_fakes import RecordingEffects, make_collector
from bonuses.bonus import Bonus
from bonuses.bonus_effects import BonusEffects
from bonuses.bonus_type import BonusType
from components.bonus_component import BonusComponent, BonusState
from components.rigid_body_component import RigidBodyComponent
from components.status_effects_component import StatusEffectsComponent
from game_objects.game_object import RenderLayer
from game_objects.game_object_collection import GameObjectCollection
from physics.physics_system import PhysicsSystem
from settings import BonusSettings
from status.status_effect import StatusEffectId

STEP = 1 / 120
SETTINGS = BonusSettings(lifetime=2.0)


def make_bonus(effects=None, position=(100, 100), collected=None, bonus_type=BonusType.SPEED):
    image = pygame.Surface((10, 10))
    return Bonus(bonus_type, position, SETTINGS, image, effects or RecordingEffects(), collected)


def world(*objects):
    physics = PhysicsSystem(solver_iterations=4, restitution=0.0)
    collection = GameObjectCollection()
    for game_object in objects:
        physics.add(game_object)
        collection.add(game_object)
    return physics, collection


def step(physics, collection, steps=1):
    for _ in range(steps):
        collection.fixed_update(STEP)
        physics.step(STEP)
        collection.update(STEP)


def test_a_tank_overlapping_the_bonus_collects_it_and_the_bonus_leaves_the_world():
    events = []
    bonus = make_bonus(collected=events.append)
    collector = make_collector(position=(110, 100))
    physics, collection = world(bonus, collector)

    step(physics, collection)

    assert bonus.state is BonusState.COLLECTED
    assert bonus not in physics.objects and bonus not in list(collection)
    (event,) = events
    assert (event.bonus_type, event.collector, event.position) == (BonusType.SPEED, collector, Vector2(100, 100))


def test_the_tank_is_not_pushed_or_slowed_by_the_pickup():
    collector = make_collector(position=(60, 100))
    collector.get_component(RigidBodyComponent).velocity = Vector2(120, 0)
    physics, collection = world(make_bonus(), collector)

    step(physics, collection, steps=60)

    assert collector.transform.position == Vector2(120, 100)
    assert collector.get_component(RigidBodyComponent).velocity == Vector2(120, 0)


def test_two_tanks_on_the_same_bonus_in_the_same_step_collect_it_once():
    effects, events = RecordingEffects(), []
    bonus = make_bonus(effects, collected=events.append)
    first, second = make_collector(position=(95, 100)), make_collector(position=(105, 100))
    physics, collection = world(bonus, first, second)

    step(physics, collection, steps=5)

    assert [collector for _, collector in effects.calls] == [first]
    assert [event.collector for event in events] == [first]


def test_a_bonus_the_tank_cannot_use_stays_available_and_is_taken_once_it_can():
    effects = RecordingEffects(accept=False)
    bonus = make_bonus(effects)
    physics, collection = world(bonus, make_collector(position=(105, 100)))

    step(physics, collection, steps=3)
    assert bonus.state is BonusState.AVAILABLE and len(effects.calls) == 3

    effects.accept = True
    step(physics, collection)
    assert bonus.state is BonusState.COLLECTED


def test_an_uncollected_bonus_expires_after_its_world_lifetime():
    events = []
    bonus = make_bonus(collected=events.append)
    physics, collection = world(bonus)

    step(physics, collection, steps=round(2.0 / STEP) - 1)
    assert bonus.state is BonusState.AVAILABLE

    step(physics, collection)
    assert bonus.state is BonusState.EXPIRED
    assert bonus not in physics.objects and bonus not in list(collection)
    assert events == []


def test_an_expired_bonus_cannot_be_collected():
    effects = RecordingEffects()
    bonus = make_bonus(effects)
    physics, collection = world(bonus)
    step(physics, collection, steps=round(2.0 / STEP))

    late = make_collector(position=(100, 100))
    physics.add(late)
    step(physics, collection)

    assert bonus.state is BonusState.EXPIRED and effects.calls == []


def test_bonus_effects_outlive_the_collected_bonus():
    bonus = make_bonus(BonusEffects(SETTINGS))
    collector = make_collector(position=(105, 100))
    physics, collection = world(bonus, collector)
    step(physics, collection)

    status = collector.get_component(StatusEffectsComponent)
    assert bonus.is_destroyed and status.is_active(StatusEffectId.SPEED_BOOST)
    step(physics, collection, steps=round(SETTINGS.speed.duration / STEP))
    assert not status.is_active(StatusEffectId.SPEED_BOOST)


def test_bonus_lies_on_the_ground_underneath_the_world_layer():
    assert Bonus.default_render_layer is RenderLayer.GROUND_DECORATIONS < RenderLayer.WORLD


def test_negative_lifetime_is_rejected():
    with pytest.raises(ValueError, match="Duration cannot be negative"):
        BonusComponent(BonusType.HEALTH, -1.0, RecordingEffects())
