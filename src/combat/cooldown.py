"""A reusable "not again until N seconds have passed" timer."""

import strings
from math_utils import TIME_EPSILON


class Cooldown:
    """Counts down from ``duration`` after ``start()``; ready once it reaches zero.

    Pure logic, advanced explicitly with ``tick(dt)``, so it is exact,
    deterministic and testable without a clock. Weapons use it for fire
    rate; the same class fits ability cooldowns or invulnerability windows.
    """

    def __init__(self, duration: float) -> None:
        if duration < 0:
            raise ValueError(strings.DURATION_NEGATIVE.format(duration=duration))
        self._duration = duration
        self._remaining = 0.0

    @property
    def duration(self) -> float:
        return self._duration

    @property
    def remaining(self) -> float:
        return self._remaining

    @property
    def is_ready(self) -> bool:
        return self._remaining <= TIME_EPSILON

    def start(self) -> None:
        self._remaining = self._duration

    def tick(self, delta_time: float) -> None:
        self._remaining = max(0.0, self._remaining - delta_time)
