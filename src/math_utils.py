"""Small numeric helpers shared by simulation code."""


def move_towards(current: float, target: float, max_delta: float) -> float:
    """Move ``current`` toward ``target`` by at most ``max_delta``, never overshooting.

    This is the building block of the tank's inertia. With
    ``max_delta = rate * dt`` a value changes at a fixed rate per second,
    which is frame-rate independent and lands exactly on the target
    (unlike exponential smoothing, which only approaches it).
    """
    if abs(target - current) <= max_delta:
        return target
    return current + max_delta if target > current else current - max_delta


def sign(value: float) -> int:
    """-1, 0 or +1."""
    return (value > 0) - (value < 0)
