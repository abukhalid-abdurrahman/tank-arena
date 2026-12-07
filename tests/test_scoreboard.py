"""Scores: a point per round win, nothing for a draw, and the final match result."""

import pytest

from rounds.round_referee import RoundOutcome
from rounds.scoreboard import MatchResult, Scoreboard

WIN_1, WIN_2, DRAW = RoundOutcome(1), RoundOutcome(2), RoundOutcome(None)


def scoreboard_after(*outcomes):
    scoreboard = Scoreboard((1, 2), points_per_win=1)
    for outcome in outcomes:
        scoreboard.record(outcome)
    return scoreboard


@pytest.mark.parametrize(
    "outcomes, expected",
    [
        ((), {1: 0, 2: 0}),
        ((WIN_1,), {1: 1, 2: 0}),
        ((WIN_2,), {1: 0, 2: 1}),
        ((DRAW,), {1: 0, 2: 0}),
        ((WIN_1, DRAW, WIN_2, WIN_1), {1: 2, 2: 1}),
    ],
    ids=["no rounds", "player 1 wins", "player 2 wins", "draw", "a mix"],
)
def test_a_round_win_is_one_point_and_a_draw_is_none(outcomes, expected):
    assert scoreboard_after(*outcomes).scores == expected


@pytest.mark.parametrize(
    "outcomes, winner",
    [
        ((WIN_1, WIN_1, WIN_2, DRAW, DRAW), 1),
        ((WIN_2, DRAW, DRAW, DRAW, DRAW), 2),
        ((WIN_1, WIN_2, DRAW, DRAW, DRAW), None),
        ((DRAW,) * 5, None),
    ],
    ids=["player 1 wins", "player 2 wins", "equal points", "all draws"],
)
def test_the_most_points_wins_the_match_and_equal_points_is_a_draw(outcomes, winner):
    result = scoreboard_after(*outcomes).result()

    assert result.winner == winner
    assert result.is_draw is (winner is None)


def test_readers_cannot_change_the_scores():
    scoreboard = scoreboard_after(WIN_1)

    with pytest.raises(TypeError):
        scoreboard.scores[2] = 99  # type: ignore[index]
    assert scoreboard.scores == {1: 1, 2: 0}


def test_the_result_is_a_snapshot_that_later_rounds_do_not_change():
    scoreboard = scoreboard_after(WIN_1)
    result = scoreboard.result()

    scoreboard.record(WIN_2)

    assert result == MatchResult(1, {1: 1, 2: 0})


def test_a_win_for_a_player_not_in_the_match_is_refused():
    with pytest.raises(LookupError, match="Player 7"):
        Scoreboard((1, 2), points_per_win=1).record(RoundOutcome(7))
