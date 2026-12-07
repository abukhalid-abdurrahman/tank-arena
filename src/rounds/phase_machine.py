"""A small, explicit state machine with timed phases, shared by the match and the round."""

from dataclasses import dataclass
from enum import Enum
from typing import FrozenSet, Generic, Mapping, Optional, TypeVar

import strings
from math_utils import TIME_EPSILON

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

    Why a shared class: the match and the round both need "be in exactly one
    phase, refuse impossible jumps, and leave some phases after a set time".
    Written twice, the timers would drift apart and one copy would forget
    to restart its clock. Here:

    * the **transition table** is data: reading it tells you every legal
      path (``FINISHED`` maps to nothing, so a finished round can never be
      finished again),
    * ``enter`` **rejects** any jump that is not in the table, loudly,
      because it means the calling code has a bug,
    * the **clock restarts** on every phase change, so time spent in one
      phase can never leak into the next,
    * ``update`` ends a timed phase **at most one phase per call**, so the
      owner sees and reacts to every phase, even after a huge frame.

    It knows nothing about tanks, scores or pygame, which keeps both
    managers testable with plain numbers.
    """

    def __init__(
        self,
        name: str,
        initial: Phase,
        transitions: Mapping[Phase, FrozenSet[Phase]],
        timeouts: Optional[Mapping[Phase, Timeout[Phase]]] = None,
    ) -> None:
        self._name = name
        self._phase = initial
        self._transitions = transitions
        self._timeouts: Mapping[Phase, Timeout[Phase]] = timeouts or {}
        self._time_in_phase = 0.0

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
        timeout = self._timeouts.get(self._phase)
        return 0.0 if timeout is None else max(0.0, timeout.duration - self._time_in_phase)

    def can_enter(self, phase: Phase) -> bool:
        return phase in self._transitions.get(self._phase, frozenset())

    def enter(self, phase: Phase) -> Phase:
        """Switch to ``phase`` and restart the clock; raise if the table does not allow it."""
        if not self.can_enter(phase):
            raise PhaseTransitionError(
                strings.PHASE_TRANSITION_INVALID.format(machine=self._name, current=self._phase.name, requested=phase.name)
            )
        self._phase = phase
        self._time_in_phase = 0.0
        return phase

    def update(self, delta_time: float) -> Optional[Phase]:
        """Let time pass; return the phase entered because a timed phase ran out, or None."""
        self._time_in_phase += delta_time
        timeout = self._timeouts.get(self._phase)
        if timeout is None or self.time_left_in_phase > TIME_EPSILON:
            return None
        return self.enter(timeout.next_phase)
