"""The kinds of bonus that can appear in the arena."""

from enum import Enum, auto


class BonusType(Enum):
    """One member per bonus. What each does is configuration plus one rule in ``BonusEffects``.

    An enum with data-driven settings instead of a class per bonus: the
    four bonuses differ only in their numbers, sprite and the one thing
    they change, so a class hierarchy would add files without adding
    behavior.
    """

    HEALTH = auto()  # restores health
    SPEED = auto()  # timed movement speed boost
    SHIELD = auto()  # timed protection from damage
    WEAPON = auto()  # refills ammunition
