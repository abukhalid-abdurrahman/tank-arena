"""Pure functions that turn raw input readings into normalized axis values.

No pygame here: these rules are the heart of "an axis means the same thing
whatever the device", so they are tested directly with plain numbers.
"""

from typing import Iterable

AXIS_MIN = -1.0
AXIS_MAX = 1.0
AXIS_REST = 0.0


def clamp_axis(value: float) -> float:
    return max(AXIS_MIN, min(AXIS_MAX, value))


def digital_axis(positive_pressed: bool, negative_pressed: bool) -> float:
    """Axis value from two opposing buttons: +1, -1, or 0.

    Conflict policy: holding both directions cancels out to 0. This is
    the predictable choice for a two-player shared keyboard. "Last key
    wins" would need extra history state for little gain.
    """
    return float(positive_pressed) - float(negative_pressed)


def apply_dead_zone(value: float, dead_zone: float) -> float:
    """Zero out small stick deflections and rescale the rest to the full range.

    Rescaling keeps the response continuous: just past the dead zone the
    output starts near 0 instead of jumping to ``dead_zone``. That gives
    fine control at low speeds. Each axis is handled on its own
    (an axial dead zone), which is enough for a tank driven by separate
    move and rotate axes.
    """
    magnitude = abs(value)
    if magnitude <= dead_zone:
        return AXIS_REST
    rescaled = (min(magnitude, AXIS_MAX) - dead_zone) / (AXIS_MAX - dead_zone)
    return rescaled if value > 0 else -rescaled


def shape_analog(value: float, dead_zone: float, sensitivity: float) -> float:
    """Dead zone first, then sensitivity, then clamp to [-1, 1]."""
    return clamp_axis(apply_dead_zone(value, dead_zone) * sensitivity)


def strongest(values: Iterable[float]) -> float:
    """Combine several sources for one axis: the value furthest from rest wins.

    With a stick and a D-pad bound to the same axis, a resting stick (0)
    must not cancel out a pressed D-pad (1). Adding the values would also
    let two sources push past 1.0.
    """
    return max(values, key=abs, default=AXIS_REST)
