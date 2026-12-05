"""Physical layout of the Sony DualSense controller, as pygame's joystick API reports it.

All raw pygame axis and button indices live here and nowhere else. The
numbers follow the PS5 mapping documented by pygame (SDL's HIDAPI driver).
Supporting another controller model would mean adding another layout,
without touching the rest of the input system.
"""

from enum import Enum


class DualSenseAxis(Enum):
    """Analog inputs. Values are pygame axis indices."""

    LEFT_STICK_X = 0
    LEFT_STICK_Y = 1
    RIGHT_STICK_X = 2
    RIGHT_STICK_Y = 3
    L2 = 4
    R2 = 5

    @property
    def is_vertical(self) -> bool:
        return self in (DualSenseAxis.LEFT_STICK_Y, DualSenseAxis.RIGHT_STICK_Y)

    @property
    def is_trigger(self) -> bool:
        return self in (DualSenseAxis.L2, DualSenseAxis.R2)


class DualSenseButton(Enum):
    """Digital inputs. Values are pygame button indices."""

    CROSS = 0
    CIRCLE = 1
    SQUARE = 2
    TRIANGLE = 3
    CREATE = 4
    PS = 5
    OPTIONS = 6
    L3 = 7
    R3 = 8
    L1 = 9
    R1 = 10
    DPAD_UP = 11
    DPAD_DOWN = 12
    DPAD_LEFT = 13
    DPAD_RIGHT = 14
    TOUCHPAD = 15
