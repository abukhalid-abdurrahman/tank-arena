"""State objects with a lifecycle, and the machine that switches between them safely."""

from abc import ABC, abstractmethod
from enum import Enum
from typing import ClassVar, Dict, FrozenSet, Generic, Iterable, Mapping, Optional, TypeVar

import pygame

import strings
from state_machines.phase_machine import PhaseMachine

StateId = TypeVar("StateId", bound=Enum)


class GameState(ABC, Generic[StateId]):
    """One state of a game flow (State pattern): it owns its own update, drawing and input.

    Lifecycle, driven by ``GameStateMachine``:
        enter -> (handle_command* -> update -> render)* -> exit

    Like a Scene, a state never switches states itself: ``update`` and
    ``handle_command`` *return* the id of the state to go to, or None to
    stay. The machine validates the request against its transition table
    and switches at a safe moment. So a state only knows the ids of its
    successors, and a test checks a transition by checking a return value.
    """

    state_id: ClassVar[Enum]

    def enter(self, previous: Optional["GameState[StateId]"]) -> None:
        """Called when the state becomes active; ``previous`` is the state just left (None at start)."""

    def exit(self) -> None:
        """Called when the state stops being active: undo whatever ``enter`` set up."""

    def handle_command(self, command: object) -> Optional[StateId]:
        """React to a command (e.g. "pause", a menu choice); return the state to switch to, or None.

        A command is any value the game defines (an enum, a small dataclass
        carrying the player who gave it); the machine only passes it on.
        """
        return None

    def update(self, delta_time: float) -> Optional[StateId]:
        """Advance by ``delta_time`` seconds; return the state to switch to, or None."""
        return None

    @abstractmethod
    def render(self, surface: pygame.Surface) -> None:
        """Draw this state; must not change game state."""


class GameStateMachine(Generic[StateId]):
    """Owns the active state and performs every switch, in one place.

    Guarantees:

    * **exactly one active state**: only it receives commands, updates and
      render calls, so two states can never process the same frame,
    * **validated transitions**: a request that is not in the transition
      table raises ``PhaseTransitionError`` (a ``PhaseMachine`` keeps the
      table), because it is a bug, not a situation to recover from,
    * **lifecycle order**: the old state's ``exit`` runs before the new
      state's ``enter``, and the new state learns which state it replaced,
    * **safe timing**: a request is never applied in the middle of a
      state's work. Commands (input) are queued and applied at the start
      of the next ``update``, before anything moves; a state's own request
      from ``update`` is applied right after that update returns. Only the
      first request of a frame counts, so two players pressing pause in
      the same frame pause the game once instead of pausing and resuming.
    """

    def __init__(
        self,
        name: str,
        states: Iterable[GameState[StateId]],
        transitions: Mapping[StateId, FrozenSet[StateId]],
        initial: StateId,
    ) -> None:
        self._states: Dict[Enum, GameState[StateId]] = {state.state_id: state for state in states}
        if initial not in self._states:
            raise LookupError(strings.STATE_NOT_REGISTERED.format(machine=name, state=initial.name))
        self._phases = PhaseMachine(name, initial, transitions)
        self._pending: Optional[StateId] = None
        self._running = True
        self.current.enter(None)

    @property
    def current_id(self) -> StateId:
        return self._phases.phase

    @property
    def current(self) -> GameState[StateId]:
        return self._states[self._phases.phase]

    def handle_command(self, command: object) -> None:
        """Pass a command to the active state; a resulting switch waits for the next ``update``."""
        if self._running:
            self._request(self.current.handle_command(command))

    def update(self, delta_time: float) -> None:
        if not self._running:
            return
        self._apply_pending()
        self._request(self.current.update(delta_time))
        self._apply_pending()

    def render(self, surface: pygame.Surface) -> None:
        self.current.render(surface)

    def shutdown(self) -> None:
        """Exit the active state for good (e.g. the scene is left); later calls do nothing."""
        if self._running:
            self._running = False
            self._pending = None
            self.current.exit()

    def _request(self, state_id: Optional[StateId]) -> None:
        if state_id is not None and self._pending is None and state_id is not self.current_id:
            self._pending = state_id

    def _apply_pending(self) -> None:
        if self._pending is None:
            return
        next_id, self._pending = self._pending, None
        previous = self.current
        self._phases.enter(next_id)  # validates; raises before anything is exited
        previous.exit()
        self.current.enter(previous)
