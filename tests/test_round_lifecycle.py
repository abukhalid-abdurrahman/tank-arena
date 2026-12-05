"""Round phases: FIGHTING -> ENDING -> RESULT -> FINISHED, driven by an outcome and then by time."""

import pytest

from rounds.round_lifecycle import RoundLifecycle, RoundPhase
from rounds.round_referee import RoundOutcome
from settings import RoundSettings

SETTINGS = RoundSettings(ending_duration=1.0, result_duration=2.0)
FRAME = 0.25


def lifecycle():
    return RoundLifecycle((1, 2), SETTINGS)


def run(round_lifecycle, seconds):
    """Advance in whole frames and return every phase entered."""
    entered = [round_lifecycle.update(FRAME) for _ in range(round(seconds / FRAME))]
    return [phase for phase in entered if phase is not None]


def test_fighting_continues_while_both_players_remain():
    round_lifecycle = lifecycle()

    assert run(round_lifecycle, 10.0) == []
    assert round_lifecycle.phase is RoundPhase.FIGHTING
    assert round_lifecycle.outcome is None


def test_an_elimination_ends_the_fight_on_the_next_update():
    round_lifecycle = lifecycle()
    round_lifecycle.eliminate(2)

    assert round_lifecycle.phase is RoundPhase.FIGHTING  # judged in update, not on the spot
    assert round_lifecycle.update(FRAME) is RoundPhase.ENDING
    assert round_lifecycle.outcome == RoundOutcome(winner=1)


def test_both_eliminated_before_the_update_is_a_draw():
    round_lifecycle = lifecycle()
    round_lifecycle.eliminate(1)
    round_lifecycle.eliminate(2)

    round_lifecycle.update(FRAME)

    assert round_lifecycle.outcome == RoundOutcome(winner=None)


def test_phases_follow_their_configured_durations():
    round_lifecycle = lifecycle()
    round_lifecycle.eliminate(1)
    round_lifecycle.update(FRAME)

    assert run(round_lifecycle, 0.75) == []
    assert run(round_lifecycle, FRAME) == [RoundPhase.RESULT]
    assert round_lifecycle.time_left_in_phase == pytest.approx(2.0)
    assert run(round_lifecycle, 1.75) == []
    assert round_lifecycle.time_left_in_phase == pytest.approx(0.25)
    assert run(round_lifecycle, FRAME) == [RoundPhase.FINISHED]


def test_every_phase_is_entered_once_even_with_a_huge_frame():
    round_lifecycle = lifecycle()
    round_lifecycle.eliminate(1)

    entered = [round_lifecycle.update(100.0) for _ in range(5)]

    assert entered == [RoundPhase.ENDING, RoundPhase.RESULT, RoundPhase.FINISHED, None, None]


def test_eliminations_after_the_fight_are_ignored():
    round_lifecycle = lifecycle()
    round_lifecycle.eliminate(2)
    round_lifecycle.update(FRAME)

    round_lifecycle.eliminate(1)
    run(round_lifecycle, 10.0)

    assert round_lifecycle.outcome == RoundOutcome(winner=1)


def test_untimed_phases_report_no_time_left():
    assert lifecycle().time_left_in_phase == 0.0
