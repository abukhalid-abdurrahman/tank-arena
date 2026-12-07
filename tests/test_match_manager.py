"""The match: the match countdown, five rounds with transitions, scores, the final result and a restart."""

import pytest

from round_fakes import RecordingStage
from rounds.match_manager import MatchManager, MatchPhase
from state_machines.phase_machine import PhaseTransitionError
from rounds.round_lifecycle import RoundPhase
from rounds.round_referee import RoundOutcome
from settings import MatchSettings, RoundSettings

MATCH = MatchSettings(total_rounds=5, start_countdown=2.0)
ROUNDS = RoundSettings(countdown_duration=1.0, ending_duration=1.0, result_duration=2.0)
FRAME = 0.25
PLAYERS = (1, 2)
DRAW = None


class Match:
    """A MatchManager with a recording stage, plus helpers that play whole rounds."""

    def __init__(self, settings=MATCH, start=True):
        self.stage = RecordingStage()
        self.announced = []
        self.manager = MatchManager(PLAYERS, settings, ROUNDS, self.stage, on_round_finished=self.announced.append)
        if start:
            self.manager.start()

    def run(self, seconds):
        for _ in range(round(seconds / FRAME)):
            self.manager.update(FRAME)

    def run_until(self, condition, limit_seconds=60.0):
        for _ in range(round(limit_seconds / FRAME)):
            if condition():
                return
            self.manager.update(FRAME)
        raise AssertionError("condition not reached in time")

    def round_phase(self):
        current = self.manager.current_round
        return None if current is None else current.phase

    def play_round(self, winner):
        """Fight until combat starts, knock out the loser(s), and wait until the round is FINISHED."""
        self.run_until(lambda: self.manager.is_combat_active)
        losers = [player for player in PLAYERS if player != winner]
        for loser in losers:
            self.manager.eliminate(loser)
        self.run_until(lambda: self.round_phase() is RoundPhase.FINISHED)

    def play_match(self, *winners):
        for winner in winners:
            self.play_round(winner)


# --- Match lifecycle --------------------------------------------------------------------


def test_a_new_match_is_initializing_with_no_round_and_no_score():
    manager = Match(start=False).manager

    assert manager.phase is MatchPhase.INITIALIZING
    assert (manager.current_round, manager.completed_rounds, manager.result) == (None, 0, None)
    assert manager.scores == {1: 0, 2: 0}
    assert manager.total_rounds == 5


def test_nothing_happens_before_the_match_is_started():
    match = Match(start=False)

    match.run(30.0)

    assert match.manager.phase is MatchPhase.INITIALIZING and match.stage.calls == []


def test_a_started_match_creates_round_one_on_its_next_update_with_zero_scores():
    match = Match()
    assert match.manager.phase is MatchPhase.PREPARING and match.manager.current_round is None

    match.run(FRAME)

    assert match.manager.phase is MatchPhase.IN_PROGRESS
    assert match.manager.current_round.number == 1
    assert match.manager.scores == {1: 0, 2: 0}
    assert match.manager.is_combat_active is False


def test_round_one_counts_down_the_longer_match_countdown():
    match = Match()
    match.run(2 * FRAME)  # round 1 created, then prepared
    assert match.round_phase() is RoundPhase.COUNTDOWN and match.stage.calls == ["prepare"]
    assert match.manager.current_round.time_left_in_phase == MATCH.start_countdown

    match.run(MATCH.start_countdown - FRAME)
    assert match.manager.is_combat_active is False
    match.run(FRAME)
    assert match.manager.is_combat_active and match.stage.calls == ["prepare", "start"]


def test_later_rounds_count_down_the_shorter_round_countdown():
    match = Match()
    match.play_round(1)
    match.run(ROUNDS.result_duration + FRAME)  # round 2 created and prepared

    assert match.manager.current_round.number == 2
    assert match.manager.current_round.time_left_in_phase == ROUNDS.countdown_duration
    assert ROUNDS.countdown_duration < MATCH.start_countdown


def test_a_round_win_is_worth_the_configured_points():
    match = Match(MatchSettings(start_countdown=0.0, points_per_round_win=3))

    match.play_round(2)

    assert match.manager.scores == {1: 0, 2: 3}


def test_a_match_cannot_be_started_twice():
    match = Match()

    with pytest.raises(PhaseTransitionError):
        match.manager.start()
    assert match.manager.phase is MatchPhase.PREPARING


# --- Rounds and scores ------------------------------------------------------------------


@pytest.mark.parametrize("winner", [1, 2], ids=["player 1", "player 2"])
def test_the_round_winner_gets_one_point(winner):
    match = Match()

    match.play_round(winner)

    assert match.manager.scores[winner] == 1 and sum(match.manager.scores.values()) == 1
    assert match.announced == [RoundOutcome(winner)]


def test_a_draw_gives_nobody_a_point_but_still_counts_as_a_round():
    match = Match()

    match.play_round(DRAW)

    assert match.manager.scores == {1: 0, 2: 0}
    assert match.manager.completed_rounds == 1


def test_a_finished_round_is_scored_exactly_once():
    match = Match()
    match.play_round(1)

    match.manager.eliminate(1)  # late news about a round that is over
    match.run(ROUNDS.result_duration - FRAME)

    assert match.manager.scores == {1: 1, 2: 0} and match.announced == [RoundOutcome(1)]


def test_the_next_round_starts_after_the_transition_delay_with_a_fresh_countdown():
    match = Match()
    match.play_round(1)
    first = match.manager.current_round

    match.run(ROUNDS.result_duration - FRAME)
    assert match.manager.current_round is first
    assert match.manager.time_until_next_round == pytest.approx(FRAME)

    match.run(FRAME)
    second = match.manager.current_round
    assert second is not first and second.number == 2 and second.phase is RoundPhase.PREPARING
    match.run(FRAME)
    assert second.phase is RoundPhase.COUNTDOWN and match.stage.calls[-1] == "prepare"


def test_scores_add_up_across_rounds():
    match = Match()

    match.play_match(1, 2, 1)

    assert match.manager.scores == {1: 2, 2: 1}
    assert match.manager.current_round.number == 3


# --- Finishing the match ----------------------------------------------------------------


@pytest.mark.parametrize(
    "winners, expected_winner, expected_scores",
    [
        ((1, 1, 2, DRAW, 1), 1, {1: 3, 2: 1}),
        ((2, 2, 2, 2, 2), 2, {1: 0, 2: 5}),
        ((1, 2, DRAW, DRAW, DRAW), None, {1: 1, 2: 1}),
        ((DRAW,) * 5, None, {1: 0, 2: 0}),
    ],
    ids=["player 1 wins", "player 2 wins", "equal points draw", "all draws"],
)
def test_after_five_rounds_the_match_is_finished_with_its_result(winners, expected_winner, expected_scores):
    match = Match()

    match.play_match(*winners)

    manager = match.manager
    assert manager.phase is MatchPhase.FINISHED
    assert manager.completed_rounds == 5
    assert manager.result.winner == expected_winner and manager.result.scores == expected_scores


def test_all_rounds_are_played_even_when_the_match_is_already_decided():
    match = Match()

    match.play_match(1, 1, 1)  # 3 of 5: player 2 can no longer catch up

    assert match.manager.phase is MatchPhase.IN_PROGRESS and match.manager.result is None
    match.run(ROUNDS.result_duration)
    assert match.manager.current_round.number == 4


def test_a_finished_match_starts_no_more_rounds_and_keeps_combat_off():
    match = Match()
    match.play_match(1, 2, 1, 2, 1)
    last_round = match.manager.current_round
    calls = list(match.stage.calls)

    match.run(60.0)

    assert match.manager.current_round is last_round and last_round.number == 5
    assert match.stage.calls == calls
    assert match.manager.is_combat_active is False
    assert match.manager.time_until_next_round is None
    assert match.manager.scores == {1: 3, 2: 2}


def test_the_round_count_comes_from_configuration():
    match = Match(MatchSettings(total_rounds=2, start_countdown=0.0))

    match.play_match(2, 2)

    assert match.manager.phase is MatchPhase.FINISHED and match.manager.result.winner == 2


# --- Restart ----------------------------------------------------------------------------


def assert_back_at_the_start(manager):
    assert manager.phase is MatchPhase.PREPARING
    assert (manager.scores, manager.completed_rounds, manager.result, manager.current_round) == (
        {1: 0, 2: 0},
        0,
        None,
        None,
    )


def test_a_restart_after_the_match_resets_scores_and_rounds_and_uses_the_match_countdown_again():
    match = Match()
    match.play_match(1, 1, 1, 1, 1)

    match.manager.restart()

    assert_back_at_the_start(match.manager)
    match.run(2 * FRAME)
    assert match.manager.current_round.number == 1 and match.manager.current_round.phase is RoundPhase.COUNTDOWN
    assert match.manager.current_round.time_left_in_phase == MATCH.start_countdown


def test_a_restart_in_the_middle_of_a_fight_stops_it_and_starts_over_from_round_one():
    match = Match()
    match.play_round(1)
    match.run_until(lambda: match.manager.is_combat_active)
    calls_before = len(match.stage.calls)

    match.manager.restart()

    assert match.stage.calls[calls_before:] == ["stop"]
    assert_back_at_the_start(match.manager)
    assert not match.manager.is_combat_active


@pytest.mark.parametrize("moment", ["just started", "counting down", "showing a result"])
def test_a_match_can_be_restarted_at_any_moment(moment):
    match = Match()
    if moment == "counting down":
        match.run(2 * FRAME)
    elif moment == "showing a result":
        match.play_round(2)

    match.manager.restart()

    assert_back_at_the_start(match.manager)


def test_eliminations_from_the_abandoned_round_do_not_count_in_the_new_match():
    match = Match()
    match.run_until(lambda: match.manager.is_combat_active)
    match.manager.restart()

    match.manager.eliminate(2)
    match.play_round(1)

    assert match.manager.scores == {1: 1, 2: 0} and match.manager.completed_rounds == 1
