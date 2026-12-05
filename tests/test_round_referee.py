"""Who wins a round: the last player standing; nobody left means a draw."""

import pytest

from rounds.round_referee import RoundOutcome, RoundReferee

PLAYERS = (1, 2)


@pytest.mark.parametrize(
    ("eliminated", "expected_winner"),
    [((2,), 1), ((1,), 2), ((1, 2), None), ((2, 1), None)],
    ids=["player 1 wins", "player 2 wins", "draw", "draw in the other order"],
)
def test_outcome_is_decided_by_survival(eliminated, expected_winner):
    referee = RoundReferee(PLAYERS)
    for player_id in eliminated:
        referee.eliminate(player_id)

    assert referee.resolve() == RoundOutcome(expected_winner)


def test_no_outcome_while_both_players_remain():
    referee = RoundReferee(PLAYERS)

    assert referee.resolve() is None
    assert referee.remaining == (1, 2)


def test_outcome_is_announced_exactly_once():
    referee = RoundReferee(PLAYERS)
    referee.eliminate(2)

    first = referee.resolve()

    assert first == RoundOutcome(winner=1)
    assert referee.resolve() is None
    assert referee.outcome == first


def test_a_late_elimination_does_not_change_a_decided_round():
    referee = RoundReferee(PLAYERS)
    referee.eliminate(2)
    referee.resolve()

    referee.eliminate(1)

    assert referee.outcome == RoundOutcome(winner=1)
    assert referee.remaining == (1,)


def test_eliminating_the_same_player_twice_is_harmless():
    referee = RoundReferee(PLAYERS)

    referee.eliminate(2)
    referee.eliminate(2)

    assert referee.resolve() == RoundOutcome(winner=1)


def test_unknown_player_is_rejected():
    with pytest.raises(LookupError, match="Player 9"):
        RoundReferee(PLAYERS).eliminate(9)


def test_draw_has_no_winner():
    assert RoundOutcome(winner=None).is_draw
    assert not RoundOutcome(winner=1).is_draw
