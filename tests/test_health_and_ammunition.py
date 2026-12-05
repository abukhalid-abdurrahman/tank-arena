import pytest

from components.ammunition_component import AmmunitionComponent
from components.health_component import HealthComponent
from game_objects.game_object import GameObject


def attached_health(maximum=100.0):
    return GameObject().add_component(HealthComponent(maximum))


@pytest.mark.parametrize(
    ("damage", "expected_health", "expected_lost"),
    [
        pytest.param(30, 70, 30, id="partial damage"),
        pytest.param(100, 0, 100, id="exactly lethal"),
        pytest.param(250, 0, 100, id="overkill is clamped at zero"),
        pytest.param(0, 100, 0, id="zero damage"),
    ],
)
def test_damage_lowers_health_within_bounds(damage, expected_health, expected_lost):
    health = attached_health()

    lost = health.take_damage(damage)

    assert (health.current, lost) == (expected_health, expected_lost)


def test_health_reaching_zero_is_depleted():
    health = attached_health()

    health.take_damage(60)
    assert not health.is_depleted

    health.take_damage(40)
    assert health.is_depleted


def test_listeners_hear_each_change_with_its_source():
    health = attached_health()
    events = []
    health.subscribe(events.append)
    attacker = GameObject()

    health.take_damage(40, source=attacker)
    health.take_damage(80, source=attacker)

    assert [(event.previous, event.current, event.is_depleted) for event in events] == [
        (100, 60, False),
        (60, 0, True),
    ]
    assert events[0].source is attacker


def test_no_event_when_nothing_changes():
    health = attached_health()
    health.take_damage(100)
    events = []
    health.subscribe(events.append)

    health.take_damage(10)

    assert events == []


def test_unsubscribed_listener_hears_nothing():
    health = attached_health()
    events = []
    health.subscribe(events.append)
    health.unsubscribe(events.append)

    health.take_damage(10)

    assert events == []


@pytest.mark.parametrize("maximum", [0, -5])
def test_maximum_health_must_be_positive(maximum):
    with pytest.raises(ValueError, match="Maximum health must be positive"):
        HealthComponent(maximum)


def test_negative_damage_is_rejected():
    with pytest.raises(ValueError, match="cannot be negative"):
        attached_health().take_damage(-1)


def test_ammunition_is_consumed_one_round_at_a_time():
    ammunition = AmmunitionComponent(maximum=3, initial=2)

    assert [ammunition.consume(), ammunition.consume(), ammunition.consume()] == [True, True, False]
    assert ammunition.count == 0 and ammunition.is_empty


@pytest.mark.parametrize(("maximum", "initial"), [(0, 0), (5, 6), (5, -1)])
def test_invalid_ammunition_is_rejected(maximum, initial):
    with pytest.raises(ValueError, match="Ammunition needs"):
        AmmunitionComponent(maximum, initial)
