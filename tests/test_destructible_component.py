"""A depleted object is destroyed once and reported; its effects outlive it."""

from pygame.math import Vector2

from components.destructible_component import DestructibleComponent
from components.health_component import HealthComponent
from game_objects.game_object import GameObject


def destructible(position=(10, 20), health=50.0):
    events = []
    game_object = GameObject(position=position)
    health_component = game_object.add_component(HealthComponent(health))
    game_object.add_component(DestructibleComponent(health_component, events.append))
    return game_object, health_component, events


def test_damage_that_leaves_health_does_not_destroy():
    game_object, health, events = destructible()

    health.take_damage(49)

    assert not game_object.is_destroyed and events == []


def test_depleted_object_is_destroyed_and_reported_with_its_last_position_and_attacker():
    game_object, health, events = destructible(position=(10, 20))
    attacker = GameObject()

    health.take_damage(80, source=attacker)

    assert game_object.is_destroyed
    (event,) = events
    assert event.game_object is game_object and event.source is attacker
    assert event.position == Vector2(10, 20)


def test_reported_position_is_a_copy_that_survives_the_object():
    game_object, health, events = destructible(position=(10, 20))
    health.take_damage(50)

    game_object.transform.translate((100, 100))

    assert events[0].position == Vector2(10, 20)


def test_destruction_is_reported_only_once():
    game_object, health, events = destructible()

    health.take_damage(50)
    health.take_damage(50)

    assert len(events) == 1
