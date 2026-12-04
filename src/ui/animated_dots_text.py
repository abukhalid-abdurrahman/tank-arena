"""Time-based "Loading." -> "Loading.." -> "Loading..." text animation."""

from typing import Tuple

DOT = "."
DEFAULT_MAX_DOTS = 3


class AnimatedDotsText:
    """Cycles a text through 1..max_dots trailing dots at a fixed time interval.

    This is pure logic with no pygame, so it is unit-testable and reusable
    for any "working..." indicator. The step is derived from elapsed
    *time*, not frame count, so the animation runs at the same speed at
    30 FPS and at 144 FPS.
    """

    def __init__(self, base_text: str, step_interval: float, max_dots: int = DEFAULT_MAX_DOTS) -> None:
        self._base_text = base_text
        self._step_interval = step_interval
        self._max_dots = max_dots
        self._cycle_duration = step_interval * max_dots
        self._elapsed = 0.0

    def update(self, delta_time: float) -> None:
        # Wrapping elapsed time to one cycle keeps the value small, so float
        # precision does not degrade however long the animation runs.
        self._elapsed = (self._elapsed + delta_time) % self._cycle_duration

    @property
    def text(self) -> str:
        completed_steps = int(self._elapsed // self._step_interval)
        # min() guards against float rounding landing exactly on the cycle end.
        dot_count = min(completed_steps + 1, self._max_dots)
        return self._base_text + DOT * dot_count

    @property
    def frames(self) -> Tuple[str, ...]:
        """Every text the animation can show, so callers can pre-render them once."""
        return tuple(self._base_text + DOT * dot_count for dot_count in range(1, self._max_dots + 1))
