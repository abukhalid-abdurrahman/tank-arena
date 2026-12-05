"""Frame layout of every animation sheet (the atlas).

The sheets in ``assets/animations`` are hand-drawn strips, not uniform grids:
frames have different widths, the explosion spans two rows, and the impact
sparks are scattered dots that no "find the transparent gap" algorithm can
group reliably. So each sheet's frames are *declared* here as rectangles,
the way texture-atlas tools (TexturePacker, Aseprite) export a JSON next to
the image. Code never guesses where a frame is.

These numbers describe the image files, not gameplay, so they live with the
asset catalog rather than in ``config/settings.json``. If an artist redraws a
sheet, this table is the one place to update.

Each rectangle is ``(left, top, width, height)`` in sheet pixels. Frames are
trimmed to their opaque pixels when sliced, so a rectangle only has to
*contain* its frame.
"""

from dataclasses import dataclass
from enum import Enum, auto
from typing import Mapping, Tuple

from resources.asset_catalog import AnimationSheetId

FrameRect = Tuple[int, int, int, int]

# The direction the artwork points, using the game's convention (degrees,
# clockwise, 0 = up). The muzzle flash is drawn pointing right.
ART_FACES_UP = 0.0
ART_FACES_RIGHT = 90.0


class FrameAnchor(Enum):
    """Which point of a frame is placed on the effect's position."""

    CENTER = auto()  # explosions, smoke, sparks: centered on the spot
    BACK = auto()  # a muzzle flash starts at the barrel and grows forward


@dataclass(frozen=True)
class SheetLayout:
    frames: Tuple[FrameRect, ...]
    facing_degrees: float = ART_FACES_UP
    anchor: FrameAnchor = FrameAnchor.CENTER


ANIMATION_LAYOUTS: Mapping[AnimationSheetId, SheetLayout] = {
    AnimationSheetId.MUZZLE: SheetLayout(
        frames=((15, 72, 27, 57), (55, 72, 61, 57), (128, 72, 65, 57), (203, 72, 45, 57)),
        facing_degrees=ART_FACES_RIGHT,
        anchor=FrameAnchor.BACK,
    ),
    AnimationSheetId.BULLET_IMPACT: SheetLayout(
        frames=((27, 100, 11, 53), (74, 100, 44, 53), (137, 100, 111, 53)),
    ),
    AnimationSheetId.EXPLOSION: SheetLayout(
        frames=(
            (15, 43, 21, 79),
            (52, 43, 33, 79),
            (99, 43, 53, 79),
            (162, 43, 87, 79),
            (10, 138, 83, 79),
            (109, 138, 60, 79),
        ),
    ),
    AnimationSheetId.SMOKE_CLOUD: SheetLayout(
        frames=((14, 101, 17, 44), (50, 101, 29, 44), (87, 101, 38, 44), (129, 101, 41, 44), (174, 101, 38, 44)),
    ),
}


def layout_for(sheet_id: AnimationSheetId) -> SheetLayout:
    return ANIMATION_LAYOUTS[sheet_id]
