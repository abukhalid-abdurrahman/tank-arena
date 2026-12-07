"""Logical input vocabulary: what a player *intends*, independent of any device."""

from dataclasses import dataclass
from enum import Enum, auto


class ActionType(Enum):
    """How an action's value should be read."""

    BUTTON = auto()  # discrete: pressed (1.0) or released (0.0)
    AXIS = auto()  # continuous: a normalized value in [-1.0, 1.0]


class InputAction(Enum):
    """Every intention a player can express.

    Inspired by Unity's Input System: gameplay asks for ``MOVE`` or ``SHOOT``
    and never for "W" or "Cross". Which physical inputs produce an action
    is configuration (bindings), not code.

    "Move forward / backward" and "rotate left / right" are the two
    directions of a single axis each, like Unity's 1D-axis composite.
    The W key and a pushed-up stick then both mean "MOVE = +1.0", and a
    movement component reads one number instead of combining four
    buttons and a stick itself.
    """

    MOVE = auto()  # axis: +1 = forward, -1 = backward
    ROTATE = auto()  # axis: +1 = clockwise (right), -1 = counter-clockwise (left)
    SHOOT = auto()  # button
    # button: pause / resume the battle. A player's action like the others,
    # so it is rebindable and works on a controller (Options) too; either
    # player may pause.
    PAUSE = auto()

    @property
    def action_type(self) -> ActionType:
        return ACTION_TYPES[self]


# Kept in a separate table on purpose: using the ActionType as the enum
# *value* (MOVE = ActionType.AXIS) would make every member with the same
# value an alias, so ROTATE would silently become another name for MOVE.
ACTION_TYPES = {
    InputAction.MOVE: ActionType.AXIS,
    InputAction.ROTATE: ActionType.AXIS,
    InputAction.SHOOT: ActionType.BUTTON,
    InputAction.PAUSE: ActionType.BUTTON,
}


class InputEventType(Enum):
    PRESSED = auto()  # button went from released to pressed
    RELEASED = auto()  # button went from pressed to released
    AXIS_CHANGED = auto()  # axis value changed noticeably (see PlayerInput)


@dataclass(frozen=True)
class InputEvent:
    """A change of one player's logical input. It carries no device details."""

    player_id: int
    action: InputAction
    event_type: InputEventType
    value: float
