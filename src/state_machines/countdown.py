"""A one-shot timer driven by the game loop's delta time."""

from enum import Enum, auto

import strings
from math_utils import TIME_EPSILON


class CountdownState(Enum):
    RUNNING = auto()
    COMPLETED = auto()  # reached zero; final
    CANCELLED = auto()  # stopped before reaching zero; final


class Countdown:
    """Counts ``duration`` seconds down to zero, one ``update(delta_time)`` at a time.

    Why not ``time.sleep`` or a wall-clock deadline: the countdown only
    moves when the game loop updates it. A paused game simply stops
    calling ``update``, so the countdown is frozen with nothing to
    remember, and tests advance it with exact numbers instead of waiting.

    Completion is reported by the return value of the ``update`` that
    reaches zero, and only by that one: after that (or after ``cancel``)
    the countdown is final and every further ``update`` does nothing. A
    return value instead of a callback means a cancelled countdown can
    never call back into an owner that has already moved on.
    """

    def __init__(self, duration: float) -> None:
        if duration < 0:
            raise ValueError(strings.COUNTDOWN_NEGATIVE.format(duration=duration))
        self._duration = duration
        self._remaining = duration
        self._state = CountdownState.RUNNING

    @property
    def duration(self) -> float:
        return self._duration

    @property
    def remaining(self) -> float:
        """Seconds left; 0 once completed."""
        return self._remaining

    @property
    def state(self) -> CountdownState:
        return self._state

    @property
    def is_running(self) -> bool:
        return self._state is CountdownState.RUNNING

    def update(self, delta_time: float) -> bool:
        """Let ``delta_time`` pass; True only on the call that completes the countdown."""
        if not self.is_running:
            return False
        self._remaining -= delta_time
        # Float steps never add up exactly (0.1 * 3 != 0.3), so "close enough" counts as zero.
        if self._remaining > TIME_EPSILON:
            return False
        self._remaining = 0.0
        self._state = CountdownState.COMPLETED
        return True

    def cancel(self) -> None:
        """Stop for good without completing (e.g. the phase it was timing ended early)."""
        if self.is_running:
            self._state = CountdownState.CANCELLED
