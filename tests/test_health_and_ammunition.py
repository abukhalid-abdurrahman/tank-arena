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


@pytest.mark.parametrize(
    ("damage", "expected_fraction"),
    [(0, 1.0), (25, 0.75), (100, 0.0), (150, 0.0)],
    ids=["full", "three quarters", "empty", "overkill"],
)
def test_fraction_is_the_share_of_maximum_health_left(damage, expected_fraction):
    health = attached_health()

    health.take_damage(damage)

    assert health.fraction == expected_fraction


def test_zero_damage_is_silent_and_never_depletes():
    health = attached_health()
    changes = []
    health.subscribe(changes.append)

    health.take_damage(0)

    assert changes == [] and not health.is_depleted


def test_depletion_is_reported_exactly_once():
    health = attached_health()
    depleted = []
    health.subscribe(lambda change: depleted.append(change) if change.is_depleted else None)

    health.take_damage(100)
    lost_afterwards = health.take_damage(50)

    assert len(depleted) == 1
    assert (lost_afterwards, health.current) == (0, 0)


class FixedStats:
    """A StatSource with constant multipliers."""

    def __init__(self, **multipliers):
        self._multipliers = multipliers

    def multiplier(self, stat):
        return self._multipliers.get(stat.name, 1.0)


@pytest.mark.parametrize(
    ("damage_taken", "expected_health"),
    [(1.0, 80), (0.5, 90), (0.0, 100)],
    ids=["normal", "half damage", "shielded"],
)
def test_incoming_damage_is_scaled_by_the_damage_taken_stat(damage_taken, expected_health):
    health = GameObject().add_component(HealthComponent(100, FixedStats(DAMAGE_TAKEN=damage_taken)))

    health.take_damage(20)

    assert health.current == expected_health


def test_shielded_damage_is_silent():
    health = GameObject().add_component(HealthComponent(100, FixedStats(DAMAGE_TAKEN=0.0)))
    changes = []
    health.subscribe(changes.append)

    assert health.take_damage(50) == 0
    assert changes == []


@pytest.mark.parametrize(
    ("damage", "heal", "expected_health", "expected_restored"),
    [
        pytest.param(50, 30, 80, 30, id="partial heal"),
        pytest.param(50, 80, 100, 50, id="capped at maximum"),
        pytest.param(0, 30, 100, 0, id="full health gains nothing"),
        pytest.param(100, 30, 0, 0, id="no revival from zero"),
    ],
)
def test_healing_restores_health_within_bounds(damage, heal, expected_health, expected_restored):
    health = attached_health()
    health.take_damage(damage)

    restored = health.heal(heal)

    assert (health.current, restored) == (expected_health, expected_restored)


def test_healing_is_published_like_any_other_change():
    health = attached_health()
    health.take_damage(50)
    changes = []
    health.subscribe(changes.append)

    health.heal(20)

    (change,) = changes
    assert (change.previous, change.current) == (50, 70)


def test_negative_healing_is_rejected():
    with pytest.raises(ValueError, match="Healing cannot be negative"):
        attached_health().heal(-1)


@pytest.mark.parametrize(
    ("spent", "refill", "expected_count", "expected_added"),
    [(10, 5, 25, 5), (10, 15, 30, 10), (0, 15, 30, 0)],
    ids=["partial refill", "capped at maximum", "full supply gains nothing"],
)
def test_refilling_ammunition_stays_within_the_maximum(spent, refill, expected_count, expected_added):
    ammunition = GameObject().add_component(AmmunitionComponent(maximum=30, initial=30))
    for _ in range(spent):
        ammunition.consume()

    added = ammunition.refill(refill)

    assert (ammunition.count, added) == (expected_count, expected_added)


def test_negative_refill_is_rejected():
    with pytest.raises(ValueError, match="Refill amount cannot be negative"):
        GameObject().add_component(AmmunitionComponent(maximum=30, initial=0)).refill(-1)
