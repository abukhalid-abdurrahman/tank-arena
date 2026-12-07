"""Match scores: one point per round won, and the final result."""

from dataclasses import dataclass
from types import MappingProxyType
from typing import Dict, Iterable, Mapping, Optional

import strings
from rounds.round_referee import RoundOutcome

# A round win is worth one point; a draw is worth nothing to anyone.
POINTS_PER_ROUND_WIN = 1


@dataclass(frozen=True)
class MatchResult:
    """The final result of a match. ``winner`` is a player id, or None for a draw."""

    winner: Optional[int]
    scores: Mapping[int, int]

    @property
    def is_draw(self) -> bool:
        return self.winner is None


class Scoreboard:
    """Points per player for one match; the only place a score can change.

    Readers (a future score display, tests) get ``scores``, a read-only
    view: they can watch the numbers but cannot edit them. The only writer
    is ``record``, called by the MatchManager once per finished round.

    A new match gets a new Scoreboard, so a round restart can never reset
    the scores by accident: nothing in a round has access to this object.
    """

    def __init__(self, player_ids: Iterable[int]) -> None:
        self._points: Dict[int, int] = {player_id: 0 for player_id in player_ids}

    @property
    def scores(self) -> Mapping[int, int]:
        """Points per player id, read-only."""
        return MappingProxyType(self._points)

    def record(self, outcome: RoundOutcome) -> None:
        """Count a finished round: the winner gets a point, a draw changes nothing."""
        if outcome.winner is None:
            return
        if outcome.winner not in self._points:
            raise LookupError(strings.ROUND_UNKNOWN_PLAYER.format(player_id=outcome.winner))
        self._points[outcome.winner] += POINTS_PER_ROUND_WIN

    def result(self) -> MatchResult:
        """The player with the most points wins; a shared top score is a draw."""
        best = max(self._points.values())
        leaders = [player_id for player_id, points in self._points.items() if points == best]
        winner = leaders[0] if len(leaders) == 1 else None
        return MatchResult(winner, MappingProxyType(dict(self._points)))
