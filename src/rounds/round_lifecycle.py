"""The phases of one round, from resetting the battlefield to the declared result."""

from enum import Enum, auto
from typing import Callable, Dict, FrozenSet, Iterable, Mapping, Optional, Protocol

from rounds.round_referee import RoundOutcome, RoundReferee
from settings import RoundSettings
from state_machines.phase_machine import PhaseMachine, Timeout

ROUND_MACHINE_NAME = "Round"


class RoundPhase(Enum):
    """One explicit phase instead of flags such as ``is_countdown_active`` and ``is_round_over``."""

    PREPARING = auto()  # created, not started: the battlefield is reset on the first update
    COUNTDOWN = auto()  # tanks wait at their spawn points, controls locked
    PLAYING = auto()  # players drive and shoot; eliminations count
    ENDING = auto()  # outcome decided; controls locked, explosions play out
    FINISHED = auto()  # outcome final; the result is shown until the match moves on


# Every legal step. A round only ever moves forward, and FINISHED is a dead
# end, so a round can be finished (and scored) exactly once.
ROUND_TRANSITIONS: Mapping[RoundPhase, FrozenSet[RoundPhase]] = {
    RoundPhase.PREPARING: frozenset({RoundPhase.COUNTDOWN}),
    RoundPhase.COUNTDOWN: frozenset({RoundPhase.PLAYING}),
    RoundPhase.PLAYING: frozenset({RoundPhase.ENDING}),
    RoundPhase.ENDING: frozenset({RoundPhase.FINISHED}),
    RoundPhase.FINISHED: frozenset(),
}


class RoundStage(Protocol):
    """What a round needs from the world it is played in.

    The round decides *when* (its phases); the stage knows *how* (tanks,
    shells, bonuses, crates). This keeps the round free of pygame and game
    objects: tests drive it with a recording fake, and the real game
    passes the ``Battlefield``.
    """

    def prepare_round(self) -> None:
        """Clean slate: fresh tanks at their spawn points with controls locked, no shells or bonuses."""

    def start_combat(self) -> None:
        """Hand the controls to the players; bonuses may appear."""

    def stop_combat(self) -> None:
        """Take the controls away and remove shells and bonuses; running effects play out."""


class RoundLifecycle:
    """One round: PREPARING -> COUNTDOWN -> PLAYING -> ENDING -> FINISHED.

    A new instance is created for every round (by the ``MatchManager``),
    so a round never has to be "reset": its referee, phase and clock all
    start fresh by construction.

    Phases end either on **time** (COUNTDOWN, ENDING: see the timeouts
    below) or on an **event**:

    * PREPARING ends on the first ``update``, right after the stage has
      been reset, so the reset happens inside the game loop, not in a
      constructor,
    * PLAYING ends when the referee declares an outcome. That is judged in
      ``update``, which the scene calls once per frame *after* all physics
      steps, so two tanks destroyed in the same frame produce a draw
      instead of a win for whoever was processed second.

    Entering PLAYING starts combat and entering ENDING stops it. Those two
    calls are the only places that switch gameplay on and off, so "is
    combat active?" has one answer: the round is PLAYING.
    """

    def __init__(
        self,
        number: int,
        player_ids: Iterable[int],
        settings: RoundSettings,
        stage: RoundStage,
        countdown_duration: Optional[float] = None,
    ) -> None:
        """``countdown_duration`` overrides ``settings.countdown_duration`` (the match's first round counts down longer)."""
        self._number = number
        self._referee = RoundReferee(player_ids)
        self._stage = stage
        self._machine = PhaseMachine(
            ROUND_MACHINE_NAME,
            RoundPhase.PREPARING,
            ROUND_TRANSITIONS,
            timeouts={
                RoundPhase.COUNTDOWN: Timeout(
                    RoundPhase.PLAYING,
                    settings.countdown_duration if countdown_duration is None else countdown_duration,
                ),
                RoundPhase.ENDING: Timeout(RoundPhase.FINISHED, settings.ending_duration),
            },
        )
        self._entry_actions: Dict[RoundPhase, Callable[[], None]] = {
            RoundPhase.PLAYING: stage.start_combat,
            RoundPhase.ENDING: stage.stop_combat,
        }

    @property
    def number(self) -> int:
        """1 for the first round of the match."""
        return self._number

    @property
    def phase(self) -> RoundPhase:
        return self._machine.phase

    @property
    def outcome(self) -> Optional[RoundOutcome]:
        return self._referee.outcome

    @property
    def is_combat_active(self) -> bool:
        return self.phase is RoundPhase.PLAYING

    @property
    def time_in_phase(self) -> float:
        return self._machine.time_in_phase

    @property
    def time_left_in_phase(self) -> float:
        """Seconds until a timed phase ends; 0 for phases that end on an event."""
        return self._machine.time_left_in_phase

    def eliminate(self, player_id: int) -> None:
        """A player was knocked out. Counts only while the round is being played."""
        if self.is_combat_active:
            self._referee.eliminate(player_id)

    def update(self, delta_time: float) -> Optional[RoundPhase]:
        """Advance the round; return the phase entered during this update, or None."""
        phase = self.phase
        if phase is RoundPhase.PREPARING:
            self._stage.prepare_round()
            return self._enter(RoundPhase.COUNTDOWN)
        if phase is RoundPhase.PLAYING:
            # PLAYING has no time limit; updating the machine only keeps its
            # clock (``time_in_phase``) running, e.g. for the "FIGHT!" message.
            self._machine.update(delta_time)
            return self._enter(RoundPhase.ENDING) if self._referee.resolve() is not None else None
        entered = self._machine.update(delta_time)
        if entered is not None:
            self._run_entry_action(entered)
        return entered

    def _enter(self, phase: RoundPhase) -> RoundPhase:
        self._machine.enter(phase)
        self._run_entry_action(phase)
        return phase

    def _run_entry_action(self, phase: RoundPhase) -> None:
        action = self._entry_actions.get(phase)
        if action is not None:
            action()
