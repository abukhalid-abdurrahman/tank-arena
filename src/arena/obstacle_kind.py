"""The kinds of obstacle a level can place."""

from enum import Enum, auto


class ObstacleKind(Enum):
    """Each kind has its own sprite, size, collider and toughness in ``ArenaSettings.obstacles``."""

    CRATE = auto()
    OIL_BARREL = auto()
    THREE_ROCKS = auto()


class ColliderKind(Enum):
    """How an obstacle's solid footprint is described."""

    # A rectangle of the configured size: right for boxy sprites (crates, barrels).
    BOX = auto()
    # The sprite's own opaque pixels: right for irregular outlines (the rock pile).
    PIXEL_MASK = auto()
