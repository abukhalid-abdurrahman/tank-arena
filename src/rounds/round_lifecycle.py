"""The phases of one round, from the first shot to the start of the next round."""

from enum import Enum, auto
from typing import Callable, Iterable, Mapping, Optional, Tuple

from math_utils import TIME_EPSILON
from rounds.round_referee import RoundOutcome, RoundReferee
from settings import RoundSettings


class RoundPhase(Enum):
    """One explicit phase instead of flags such as ``is_round_over`` and ``is_showing_result``."""

    FIGHTING = auto()  # players drive and shoot; eliminations count
    ENDING = auto()  # outcome decided; controls locked, explosions play out
    RESULT = auto()  # the outcome is shown
    FINISHED = auto()  # time to start the next round


PhaseDuration = Callable[[RoundSettings], float]

# Timed phases: (next phase, how long this phase lasts). FIGHTING is not
# here because it ends on an event (the outcome), not after a time.
TIMED_PHASES: Mapping[RoundPhase, Tuple[RoundPhase, PhaseDuration]] = {
    RoundPhase.ENDING: (RoundPhase.RESULT, lambda settings: settings.ending_duration),
    RoundPhase.RESULT: (RoundPhase.FINISHED, lambda settings: settings.result_duration),
}


class RoundLifecycle:
    """A small state machine: FIGHTING -> ENDING -> RESULT -> FINISHED.

    It only decides *when* the round changes phase; it does not touch tanks,
    sounds or the screen. ``update`` returns the phase just entered, and the
    battle scene reacts to it (lock the controls, show the result, start the
    next round). Keeping the timing here and the reactions in the scene
    makes the whole lifecycle testable with plain numbers.

    The FIGHTING -> ENDING step happens in ``update``, after the frame's
    physics. That is the single moment the referee judges the round, so
    two tanks destroyed in the same frame produce a draw.
    """

    def __init__(self, player_ids: Iterable[int], settings: RoundSettings) -> None:
        self._referee = RoundReferee(player_ids)
        self._settings = settings
        self._phase = RoundPhase.FIGHTING
        self._time_in_phase = 0.0

    @property
    def phase(self) -> RoundPhase:
        return self._phase

    @property
    def outcome(self) -> Optional[RoundOutcome]:
        return self._referee.outcome

    @property
    def time_left_in_phase(self) -> float:
        """Seconds until a timed phase ends; 0 for phases that do not end on a timer."""
        if self._phase not in TIMED_PHASES:
            return 0.0
        _, duration = TIMED_PHASES[self._phase]
        return max(0.0, duration(self._settings) - self._time_in_phase)

    def eliminate(self, player_id: int) -> None:
        """A player was knocked out. Counts only while the round is still being fought."""
        if self._phase is RoundPhase.FIGHTING:
            self._referee.eliminate(player_id)

    def update(self, delta_time: float) -> Optional[RoundPhase]:
        """Advance the round; return the phase entered during this update, or None."""
        if self._phase is RoundPhase.FIGHTING:
            return self._enter(RoundPhase.ENDING) if self._referee.resolve() is not None else None
        if self._phase not in TIMED_PHASES:
            return None
        self._time_in_phase += delta_time
        next_phase, _ = TIMED_PHASES[self._phase]
        # One phase per update, so the scene sees (and reacts to) every phase.
        return self._enter(next_phase) if self.time_left_in_phase <= TIME_EPSILON else None

    def _enter(self, phase: RoundPhase) -> RoundPhase:
        self._phase = phase
        self._time_in_phase = 0.0
        return phase
