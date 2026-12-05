"""Decides who won a round: the last player still in it."""

from dataclasses import dataclass
from typing import Iterable, Optional, Tuple

import strings


@dataclass(frozen=True)
class RoundOutcome:
    """The result of one round. ``winner`` is a player id, or None for a draw."""

    winner: Optional[int]

    @property
    def is_draw(self) -> bool:
        return self.winner is None


class RoundReferee:
    """Tracks which players are still in the round and declares the outcome exactly once.

    The referee knows *player ids*, never tanks, health or physics. Whoever
    observes a player being knocked out reports it with ``eliminate``. The
    rule "the survivor wins" lives here and nowhere else, so it is tested
    with plain numbers.

    Eliminations are collected first and judged later, in ``resolve``. If
    both tanks are destroyed between two calls to ``resolve`` (in the same
    frame), both eliminations are already known when the round is judged,
    so the result is a draw rather than a win for whoever happened to be
    processed second.
    """

    def __init__(self, player_ids: Iterable[int]) -> None:
        self._remaining = list(dict.fromkeys(player_ids))  # unique, in the given order
        self._participants = frozenset(self._remaining)
        self._outcome: Optional[RoundOutcome] = None

    @property
    def remaining(self) -> Tuple[int, ...]:
        """Players still in the round, in their original order."""
        return tuple(self._remaining)

    @property
    def outcome(self) -> Optional[RoundOutcome]:
        return self._outcome

    def eliminate(self, player_id: int) -> None:
        """Record that ``player_id`` is out. Ignored once the outcome is decided, or if already out."""
        if player_id not in self._participants:
            raise LookupError(strings.ROUND_UNKNOWN_PLAYER.format(player_id=player_id))
        if self._outcome is None and player_id in self._remaining:
            self._remaining.remove(player_id)

    def resolve(self) -> Optional[RoundOutcome]:
        """Judge the round. Returns the outcome on the call that decides it, otherwise None."""
        if self._outcome is not None or len(self._remaining) > 1:
            return None
        winner = self._remaining[0] if self._remaining else None
        self._outcome = RoundOutcome(winner)
        return self._outcome
