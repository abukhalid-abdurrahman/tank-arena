"""One round: PREPARING -> COUNTDOWN -> PLAYING -> ENDING -> FINISHED, and what it asks of the stage."""

import pytest

from round_fakes import RecordingStage
from rounds.round_lifecycle import RoundLifecycle, RoundPhase
from rounds.round_referee import RoundOutcome
from settings import RoundSettings

SETTINGS = RoundSettings(countdown_duration=1.0, ending_duration=1.0, result_duration=2.0)
FRAME = 0.25


def new_round(settings=SETTINGS):
    stage = RecordingStage()
    return RoundLifecycle(1, (1, 2), settings, stage), stage


def run(round_lifecycle, seconds):
    """Advance in whole frames and return every phase entered."""
    entered = [round_lifecycle.update(FRAME) for _ in range(round(seconds / FRAME))]
    return [phase for phase in entered if phase is not None]


def playing_round():
    round_lifecycle, stage = new_round()
    run(round_lifecycle, 1.25)  # preparing (one update) + the 1 s countdown
    assert round_lifecycle.phase is RoundPhase.PLAYING
    return round_lifecycle, stage


# --- Preparation and countdown ----------------------------------------------------------


def test_a_new_round_waits_in_preparing_and_touches_nothing_until_it_is_updated():
    round_lifecycle, stage = new_round()

    assert (round_lifecycle.phase, round_lifecycle.number, stage.calls) == (RoundPhase.PREPARING, 1, [])


def test_the_first_update_resets_the_stage_and_starts_the_countdown():
    round_lifecycle, stage = new_round()

    assert round_lifecycle.update(FRAME) is RoundPhase.COUNTDOWN
    assert stage.calls == ["prepare"]
    assert round_lifecycle.time_left_in_phase == SETTINGS.countdown_duration  # the preparing frame is not counted


def test_combat_starts_only_when_the_countdown_ends():
    round_lifecycle, stage = new_round()
    round_lifecycle.update(FRAME)

    assert run(round_lifecycle, 0.75) == [] and round_lifecycle.is_combat_active is False
    assert run(round_lifecycle, FRAME) == [RoundPhase.PLAYING]
    assert round_lifecycle.is_combat_active is True
    assert stage.calls == ["prepare", "start"]


def test_a_knock_out_during_the_countdown_does_not_count():
    round_lifecycle, _ = new_round()
    round_lifecycle.update(FRAME)

    round_lifecycle.eliminate(2)
    run(round_lifecycle, 3.0)

    assert round_lifecycle.phase is RoundPhase.PLAYING and round_lifecycle.outcome is None


# --- Deciding the round -----------------------------------------------------------------


def test_playing_continues_while_both_players_remain():
    round_lifecycle, _ = playing_round()

    assert run(round_lifecycle, 10.0) == []
    assert round_lifecycle.outcome is None


def test_an_elimination_ends_the_fight_on_the_next_update_and_stops_combat():
    round_lifecycle, stage = playing_round()
    round_lifecycle.eliminate(2)

    assert round_lifecycle.phase is RoundPhase.PLAYING  # judged in update, not on the spot
    assert round_lifecycle.update(FRAME) is RoundPhase.ENDING
    assert round_lifecycle.outcome == RoundOutcome(winner=1)
    assert stage.calls == ["prepare", "start", "stop"]


def test_both_eliminated_before_the_update_is_a_draw():
    round_lifecycle, _ = playing_round()
    round_lifecycle.eliminate(1)
    round_lifecycle.eliminate(2)

    round_lifecycle.update(FRAME)

    assert round_lifecycle.outcome == RoundOutcome(winner=None)


def test_the_ending_lasts_its_configured_time_then_the_round_is_finished_for_good():
    round_lifecycle, stage = playing_round()
    round_lifecycle.eliminate(1)
    round_lifecycle.update(FRAME)

    assert run(round_lifecycle, 0.75) == []
    assert run(round_lifecycle, FRAME) == [RoundPhase.FINISHED]
    assert run(round_lifecycle, 100.0) == []  # FINISHED is a dead end: it is entered exactly once
    assert round_lifecycle.time_in_phase == pytest.approx(100.0)
    assert stage.calls == ["prepare", "start", "stop"]


def test_eliminations_after_the_decision_are_ignored():
    round_lifecycle, _ = playing_round()
    round_lifecycle.eliminate(2)
    round_lifecycle.update(FRAME)

    round_lifecycle.eliminate(1)
    run(round_lifecycle, 10.0)

    assert round_lifecycle.outcome == RoundOutcome(winner=1)


def test_every_phase_is_entered_once_even_with_huge_frames():
    round_lifecycle, _ = new_round()

    entered = [round_lifecycle.update(100.0) for _ in range(3)]
    round_lifecycle.eliminate(1)
    entered += [round_lifecycle.update(100.0) for _ in range(4)]

    assert entered == [
        RoundPhase.COUNTDOWN,
        RoundPhase.PLAYING,
        None,
        RoundPhase.ENDING,
        RoundPhase.FINISHED,
        None,
        None,
    ]


def test_zero_durations_still_pass_through_every_phase():
    round_lifecycle, stage = new_round(RoundSettings(countdown_duration=0.0, ending_duration=0.0))

    entered = [round_lifecycle.update(FRAME) for _ in range(2)]
    round_lifecycle.eliminate(2)
    entered += [round_lifecycle.update(FRAME) for _ in range(2)]

    assert entered == [RoundPhase.COUNTDOWN, RoundPhase.PLAYING, RoundPhase.ENDING, RoundPhase.FINISHED]
    assert stage.calls == ["prepare", "start", "stop"]


def test_the_round_clock_keeps_running_while_playing():
    # Presentation reads it (the "FIGHT!" message); PLAYING itself has no time limit.
    round_lifecycle, _ = playing_round()

    run(round_lifecycle, 2.0)

    assert round_lifecycle.phase is RoundPhase.PLAYING
    assert round_lifecycle.time_in_phase == pytest.approx(2.0)
