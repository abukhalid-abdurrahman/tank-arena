"""Timed status effects: multipliers computed from active effects, never stored in base values."""

import pytest

from components.status_effects_component import StatusEffectsComponent
from game_objects.game_object import GameObject
from status.status_effect import Stat, StatusEffect, StatusEffectId

STEP = 1 / 120
BOOST = StatusEffect(StatusEffectId.SPEED_BOOST, duration=2.0, multipliers={Stat.MOVEMENT_SPEED: 1.5})
SHIELD = StatusEffect(StatusEffectId.SHIELD, duration=1.0, multipliers={Stat.DAMAGE_TAKEN: 0.0})


def attached_status():
    return GameObject().add_component(StatusEffectsComponent())


def advance(status, seconds):
    for _ in range(round(seconds / STEP)):
        status.game_object.fixed_update(STEP)


@pytest.mark.parametrize("stat", list(Stat), ids=lambda stat: stat.name)
def test_every_stat_is_neutral_without_effects(stat):
    assert attached_status().multiplier(stat) == 1.0


def test_an_effect_scales_only_its_own_stats():
    status = attached_status()

    status.apply(BOOST)

    assert status.multiplier(Stat.MOVEMENT_SPEED) == 1.5
    assert status.multiplier(Stat.DAMAGE_TAKEN) == 1.0


def test_an_effect_lasts_exactly_its_duration_then_its_stats_return_to_normal():
    status = attached_status()
    status.apply(BOOST)

    advance(status, 2.0 - STEP)
    assert status.is_active(StatusEffectId.SPEED_BOOST)
    assert status.remaining(StatusEffectId.SPEED_BOOST) == pytest.approx(STEP)

    advance(status, STEP)
    assert not status.is_active(StatusEffectId.SPEED_BOOST)
    assert status.multiplier(Stat.MOVEMENT_SPEED) == 1.0


def test_collecting_the_same_effect_again_refreshes_it_instead_of_stacking():
    status = attached_status()
    status.apply(BOOST)
    advance(status, 1.5)

    status.apply(BOOST)

    assert status.multiplier(Stat.MOVEMENT_SPEED) == 1.5  # not 2.25
    assert status.remaining(StatusEffectId.SPEED_BOOST) == pytest.approx(2.0)


def test_different_effects_combine_and_expire_independently():
    status = attached_status()
    status.apply(BOOST)
    status.apply(SHIELD)

    advance(status, 1.0)

    assert not status.is_active(StatusEffectId.SHIELD)
    assert status.multiplier(Stat.DAMAGE_TAKEN) == 1.0
    assert status.multiplier(Stat.MOVEMENT_SPEED) == 1.5


def test_clear_ends_every_effect_at_once():
    status = attached_status()
    status.apply(BOOST)
    status.apply(SHIELD)

    status.clear()

    assert [status.multiplier(stat) for stat in Stat] == [1.0, 1.0]
    assert status.remaining(StatusEffectId.SHIELD) == 0.0


def test_a_paused_owner_does_not_use_up_its_effects():
    status = attached_status()
    status.apply(SHIELD)
    status.game_object.set_active(False)

    advance(status, 5.0)

    assert status.remaining(StatusEffectId.SHIELD) == pytest.approx(1.0)


@pytest.mark.parametrize("duration", [0.0, -1.0])
def test_an_effect_needs_a_positive_duration(duration):
    with pytest.raises(ValueError, match="Duration must be positive"):
        attached_status().apply(StatusEffect(StatusEffectId.SHIELD, duration=duration))


def test_timers_report_each_active_effect_with_its_remaining_time_oldest_first():
    status = attached_status()
    status.apply(BOOST)
    status.apply(SHIELD)

    advance(status, 0.5)

    assert [(timer.effect_id, timer.duration) for timer in status.timers()] == [
        (StatusEffectId.SPEED_BOOST, 2.0),
        (StatusEffectId.SHIELD, 1.0),
    ]
    assert [timer.remaining for timer in status.timers()] == pytest.approx([1.5, 0.5])
    assert status.timers()[0].fraction_left == pytest.approx(0.75)


def test_a_refreshed_effect_keeps_its_place_and_an_expired_one_leaves_the_timers():
    status = attached_status()
    status.apply(BOOST)
    status.apply(SHIELD)
    advance(status, 0.5)

    status.apply(BOOST)
    advance(status, 0.6)

    assert [(timer.effect_id, timer.remaining) for timer in status.timers()] == [
        (StatusEffectId.SPEED_BOOST, pytest.approx(1.4))
    ]


def test_timers_are_a_snapshot_that_cannot_change_the_effects():
    status = attached_status()
    status.apply(SHIELD)
    snapshot = status.timers()

    advance(status, 0.5)

    assert snapshot[0].remaining == 1.0 and status.remaining(StatusEffectId.SHIELD) == pytest.approx(0.5)
