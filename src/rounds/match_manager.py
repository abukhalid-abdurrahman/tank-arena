"""The match: a fixed number of rounds, the score, and the final result."""

from enum import Enum, auto
from typing import Callable, FrozenSet, Iterable, Mapping, Optional

from math_utils import TIME_EPSILON
from rounds.round_lifecycle import RoundLifecycle, RoundPhase, RoundStage
from rounds.round_referee import RoundOutcome
from rounds.scoreboard import MatchResult, Scoreboard
from settings import MatchSettings, RoundSettings
from state_machines.phase_machine import PhaseMachine

MATCH_MACHINE_NAME = "Match"
FIRST_ROUND = 1

RoundFinishedListener = Callable[[RoundOutcome], None]


class MatchPhase(Enum):
    INITIALIZING = auto()  # scores at zero, waiting for ``start``
    PREPARING = auto()  # started: the first round is created on the next update
    IN_PROGRESS = auto()  # rounds are being played one after another
    FINISHED = auto()  # every round played; the result is final


# Every way back to INITIALIZING exists only for ``restart`` (the pause
# menu's Restart); nothing calls it automatically, so a finished match
# stays finished.
MATCH_TRANSITIONS: Mapping[MatchPhase, FrozenSet[MatchPhase]] = {
    MatchPhase.INITIALIZING: frozenset({MatchPhase.PREPARING}),
    MatchPhase.PREPARING: frozenset({MatchPhase.IN_PROGRESS, MatchPhase.INITIALIZING}),
    MatchPhase.IN_PROGRESS: frozenset({MatchPhase.FINISHED, MatchPhase.INITIALIZING}),
    MatchPhase.FINISHED: frozenset({MatchPhase.INITIALIZING}),
}


class MatchManager:
    """Owns the match rules: how many rounds, who scores, when the next round starts, who won.

    It coordinates rather than plays: the current ``RoundLifecycle`` runs
    a round and tells the ``RoundStage`` (the battlefield) when to reset
    and when combat starts and stops. The match only decides *which*
    round is next and *whether* there is one. It never moves a tank,
    deals damage or draws anything, so every rule here is tested with a
    fake stage and plain numbers.

    Flow::

        INITIALIZING --start()--> PREPARING --next update--> IN_PROGRESS --last round--> FINISHED
                                                              |    ^
                                                  round finished -> result_duration -> next round

    Rules, all in one place:

    * exactly ``total_rounds`` rounds are played, never fewer: no early
      end, even when one player can no longer be caught,
    * the first round counts down ``start_countdown``, every later round
      the shorter ``rounds.countdown_duration``,
    * a round win is ``points_per_round_win`` points, a draw is none (see
      ``Scoreboard``),
    * the most points wins the match; equal points is a match draw.

    The single source of truth for "can players fight right now?" is
    ``is_combat_active``: the match is in progress *and* its current round
    is PLAYING. Nothing else keeps its own copy of that state.
    """

    def __init__(
        self,
        player_ids: Iterable[int],
        match_settings: MatchSettings,
        round_settings: RoundSettings,
        stage: RoundStage,
        on_round_finished: Optional[RoundFinishedListener] = None,
    ) -> None:
        self._player_ids = tuple(player_ids)
        self._settings = match_settings
        self._round_settings = round_settings
        self._stage = stage
        self._on_round_finished = on_round_finished
        self._machine = PhaseMachine(
            MATCH_MACHINE_NAME,
            MatchPhase.INITIALIZING,
            MATCH_TRANSITIONS,
        )
        self._reset_progress()

    # --- Read-only state, for the scene, a future score display and tests ---------------

    @property
    def phase(self) -> MatchPhase:
        return self._machine.phase

    @property
    def total_rounds(self) -> int:
        return self._settings.total_rounds

    @property
    def completed_rounds(self) -> int:
        return self._completed_rounds

    @property
    def current_round(self) -> Optional[RoundLifecycle]:
        """The round being played (or the last one, once finished); None before the first round."""
        return self._round

    @property
    def scores(self) -> Mapping[int, int]:
        """Points per player id, read-only."""
        return self._scoreboard.scores

    @property
    def result(self) -> Optional[MatchResult]:
        """The final result; None until the match is FINISHED."""
        return self._result

    @property
    def is_combat_active(self) -> bool:
        return self.phase is MatchPhase.IN_PROGRESS and self._round is not None and self._round.is_combat_active

    @property
    def time_until_next_round(self) -> Optional[float]:
        """Seconds until the next round is prepared, while a round's result is shown; otherwise None."""
        if self.phase is not MatchPhase.IN_PROGRESS or self._round is None or self._round.phase is not RoundPhase.FINISHED:
            return None
        return max(0.0, self._round_settings.result_duration - self._round.time_in_phase)

    # --- Commands -----------------------------------------------------------------------

    def start(self) -> None:
        """Begin the match once the arena is ready. Starting twice is a bug and raises."""
        self._machine.enter(MatchPhase.PREPARING)

    def restart(self) -> None:
        """Abandon this match, finished or not, and start a new one: scores and rounds back to zero.

        The new match goes through exactly the same path as the first one
        (``start``, then round 1 with the long match countdown), so a
        restart can never leave anything a fresh match would not have. The
        abandoned round's fight is stopped first; the world itself is reset
        by round 1's ``prepare_round`` like before every round. Only an
        explicit request (the pause menu's Restart) calls this; nothing
        restarts by itself.
        """
        if self.is_combat_active:
            self._stage.stop_combat()
        self._machine.enter(MatchPhase.INITIALIZING)
        self._reset_progress()
        self.start()

    def eliminate(self, player_id: int) -> None:
        """A player's tank was destroyed. The current round decides whether it still counts."""
        if self._round is not None:
            self._round.eliminate(player_id)

    def update(self, delta_time: float) -> None:
        if self.phase is MatchPhase.PREPARING:
            # Started after the arena was built: the first round begins now,
            # inside the game loop, with the longer match countdown.
            self._machine.enter(MatchPhase.IN_PROGRESS)
            self._start_next_round()
        elif self.phase is MatchPhase.IN_PROGRESS:
            self._update_rounds(delta_time)

    # --- Internals ----------------------------------------------------------------------

    def _reset_progress(self) -> None:
        self._scoreboard = Scoreboard(self._player_ids, self._settings.points_per_round_win)
        self._round: Optional[RoundLifecycle] = None
        self._completed_rounds = 0
        self._result: Optional[MatchResult] = None

    def _update_rounds(self, delta_time: float) -> None:
        current = self._round
        assert current is not None, "a match in progress always has a round"
        if current.update(delta_time) is RoundPhase.FINISHED:
            self._finish_round(current)
        elif current.phase is RoundPhase.FINISHED and current.time_in_phase >= self._transition_delay - TIME_EPSILON:
            self._start_next_round()

    @property
    def _transition_delay(self) -> float:
        return self._round_settings.result_duration

    def _finish_round(self, finished: RoundLifecycle) -> None:
        # Reached once per round: RoundLifecycle enters FINISHED exactly once.
        outcome = finished.outcome
        assert outcome is not None, "a round only finishes after its outcome is decided"
        self._scoreboard.record(outcome)
        self._completed_rounds += 1
        if self._on_round_finished is not None:
            self._on_round_finished(outcome)
        if self._completed_rounds >= self.total_rounds:
            self._result = self._scoreboard.result()
            self._machine.enter(MatchPhase.FINISHED)

    def _start_next_round(self) -> None:
        number = self._completed_rounds + 1
        countdown = self._settings.start_countdown if number == FIRST_ROUND else self._round_settings.countdown_duration
        self._round = RoundLifecycle(number, self._player_ids, self._round_settings, self._stage, countdown)
