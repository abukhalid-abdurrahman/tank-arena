"""Names of the animated effects, so configuration can refer to them."""

from enum import Enum, auto


class EffectId(Enum):
    MUZZLE_FLASH = auto()
    BULLET_IMPACT = auto()
    EXPLOSION = auto()
    SMOKE = auto()
    LARGE_EXPLOSION = auto()
    LARGE_SMOKE = auto()
