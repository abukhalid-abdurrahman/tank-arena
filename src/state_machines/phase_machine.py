"""A small, explicit state machine with timed phases, shared by the match, the round and the battle flow."""

from dataclasses import dataclass
from enum import Enum
from typing import FrozenSet, Generic, Mapping, Optional, TypeVar

import strings
from state_machines.countdown import Countdown

Phase = TypeVar("Phase", bound=Enum)


class PhaseTransitionError(RuntimeError):
    """A phase change the machine's transition table does not allow (a programming error)."""


@dataclass(frozen=True)
class Timeout(Generic[Phase]):
    """A phase that ends by itself after ``duration`` seconds, moving to ``next_phase``."""

    next_phase: Phase
    duration: float


class PhaseMachine(Generic[Phase]):
    """One current phase, the transitions allowed out of each phase, and a clock.

    Why a shared class: the match, the round and the battle's game flow all
    need "be in exactly one phase and refuse impossible jumps", and the
    match and round also leave some phases after a set time. Written
    several times, the timers would drift apart and one copy would forget
    to restart its clock. Here:

    * the **transition table** is data: reading it tells you every legal
      path (a phase that maps to nothing is a dead end),
    * ``enter`` **rejects** any jump that is not in the table, loudly,
      because it means the calling code has a bug,
    * a timed phase runs a fresh ``Countdown``, created when the phase is
      entered and **cancelled** if the phase is left early, so a timer can
      never leak into the next phase or fire twice,
    * ``update`` ends a timed phase **at most one phase per call**, so the
      owner sees and reacts to every phase, even after a huge frame.

    It knows nothing about tanks, scores or pygame, which keeps its users
    testable with plain numbers.
    """

    def __init__(
        self,
        name: str,
        initial: Phase,
        transitions: Mapping[Phase, FrozenSet[Phase]],
        timeouts: Optional[Mapping[Phase, Timeout[Phase]]] = None,
    ) -> None:
        self._name = name
        self._transitions = transitions
        self._timeouts: Mapping[Phase, Timeout[Phase]] = timeouts or {}
        self._phase = initial
        self._time_in_phase = 0.0
        self._countdown = self._countdown_for(initial)

    @property
    def phase(self) -> Phase:
        return self._phase

    @property
    def time_in_phase(self) -> float:
        """Seconds since the current phase was entered."""
        return self._time_in_phase

    @property
    def time_left_in_phase(self) -> float:
        """Seconds until a timed phase ends; 0 for phases that end on an event instead."""
        return 0.0 if self._countdown is None else self._countdown.remaining

    def can_enter(self, phase: Phase) -> bool:
        return phase in self._transitions.get(self._phase, frozenset())

    def enter(self, phase: Phase) -> Phase:
        """Switch to ``phase``, restart the clock and the phase's countdown; raise if the table forbids it."""
        if not self.can_enter(phase):
            raise PhaseTransitionError(
                strings.PHASE_TRANSITION_INVALID.format(machine=self._name, current=self._phase.name, requested=phase.name)
            )
        if self._countdown is not None:
            self._countdown.cancel()
        self._phase = phase
        self._time_in_phase = 0.0
        self._countdown = self._countdown_for(phase)
        return phase

    def update(self, delta_time: float) -> Optional[Phase]:
        """Let time pass; return the phase entered because a timed phase ran out, or None."""
        self._time_in_phase += delta_time
        if self._countdown is None or not self._countdown.update(delta_time):
            return None
        return self.enter(self._timeouts[self._phase].next_phase)

    def _countdown_for(self, phase: Phase) -> Optional[Countdown]:
        timeout = self._timeouts.get(phase)
        return None if timeout is None else Countdown(timeout.duration)
