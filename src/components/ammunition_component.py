"""A finite supply of shots."""

import strings
from components.component import Component


class AmmunitionComponent(Component):
    """How many shots an object has left.

    Kept apart from the weapon on purpose: the weapon decides *how* to
    fire, this decides *whether there is anything to fire*. A future HUD
    reads it, and the weapon bonus refills it, without either touching
    the weapon.
    """

    def __init__(self, maximum: int, initial: int) -> None:
        super().__init__()
        if maximum < 1 or not 0 <= initial <= maximum:
            raise ValueError(strings.AMMUNITION_INVALID.format(initial=initial, maximum=maximum))
        self._maximum = maximum
        self._count = initial

    @property
    def count(self) -> int:
        return self._count

    @property
    def maximum(self) -> int:
        return self._maximum

    @property
    def is_empty(self) -> bool:
        return self._count == 0

    def refill(self, amount: int) -> int:
        """Add up to ``amount`` rounds (never above the maximum); return how many were added."""
        if amount < 0:
            raise ValueError(strings.REFILL_NEGATIVE.format(amount=amount))
        added = min(amount, self._maximum - self._count)
        self._count += added
        return added

    def consume(self) -> bool:
        """Use one round; False (and nothing changes) when empty."""
        if self.is_empty:
            return False
        self._count -= 1
        return True
