"""Input configuration schema: device assignment and bindings for each player.

A binding follows the classic "positive / negative" axis model:

* an AXIS action's value is ``positive - negative``. W gives MOVE +1, S
  gives MOVE -1, W+S gives 0. Analog stick axes can also feed it.
* a BUTTON action is pressed while any of its ``positive`` inputs is held.

Keyboard keys are written by their pygame names ("w", "space", "up",
"right ctrl"). They are resolved to key codes when the input system is
built, after pygame has started.
"""

from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Sequence, Tuple

import strings
from input_system.actions import ActionType, InputAction
from input_system.dualsense_layout import DualSenseAxis, DualSenseButton
from settings.schema import bounded, required

# Stick noise on a resting DualSense stays well below this; keep some
# range left above the dead zone for actual input.
MAX_DEAD_ZONE = 0.9
MIN_SENSITIVITY = 0.1
MAX_SENSITIVITY = 5.0


class InputDeviceType(Enum):
    KEYBOARD = auto()
    CONTROLLER = auto()


@dataclass(frozen=True)
class KeyBindingSettings:
    """Keyboard keys that drive one action."""

    action: InputAction = required()
    positive: Tuple[str, ...] = required(minimum=1)
    negative: Tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if self.action.action_type is ActionType.BUTTON and self.negative:
            raise ValueError(strings.INPUT_BUTTON_HAS_NEGATIVE.format(action=self.action.name))


@dataclass(frozen=True)
class ControllerBindingSettings:
    """Controller axes and buttons that drive one action."""

    action: InputAction = required()
    axes: Tuple[DualSenseAxis, ...] = ()
    positive_buttons: Tuple[DualSenseButton, ...] = ()
    negative_buttons: Tuple[DualSenseButton, ...] = ()

    def __post_init__(self) -> None:
        if self.action.action_type is ActionType.BUTTON and (self.axes or self.negative_buttons):
            raise ValueError(strings.INPUT_BUTTON_HAS_AXES.format(action=self.action.name))
        if not (self.axes or self.positive_buttons or self.negative_buttons):
            raise ValueError(strings.INPUT_BINDING_EMPTY.format(action=self.action.name))


@dataclass(frozen=True)
class ControllerResponseSettings:
    """How raw analog stick values are shaped into axis values."""

    # Stick deflection below this fraction counts as 0. Analog sticks never
    # rest exactly at 0, so without this a "released" stick makes the tank creep.
    dead_zone: float = bounded(0.15, minimum=0.0, maximum=MAX_DEAD_ZONE)
    # Multiplier applied after the dead zone; above 1, full speed is reached
    # before the stick is fully pushed.
    sensitivity: float = bounded(1.0, minimum=MIN_SENSITIVITY, maximum=MAX_SENSITIVITY)


@dataclass(frozen=True)
class PlayerInputSettings:
    """One player's device and bindings.

    Both keyboard and controller bindings are kept, so switching a player
    between devices only means changing ``device``.
    """

    player_id: int = required(minimum=1)
    device: InputDeviceType = InputDeviceType.KEYBOARD
    # Which connected controller this player uses: 0 = first connected, 1 = second, ...
    controller_slot: int = bounded(0, minimum=0)
    keyboard: Tuple[KeyBindingSettings, ...] = ()
    controller: Tuple[ControllerBindingSettings, ...] = ()

    def __post_init__(self) -> None:
        _require_unique_actions(self.keyboard)
        _require_unique_actions(self.controller)


def _require_unique_actions(bindings: Sequence[object]) -> None:
    actions = [binding.action for binding in bindings]  # type: ignore[attr-defined]
    duplicates = sorted({action.name for action in actions if actions.count(action) > 1})
    if duplicates:
        raise ValueError(strings.INPUT_DUPLICATE_ACTIONS.format(actions=", ".join(duplicates)))


def _default_controller_bindings() -> Tuple[ControllerBindingSettings, ...]:
    return (
        ControllerBindingSettings(
            action=InputAction.MOVE,
            axes=(DualSenseAxis.LEFT_STICK_Y,),
            positive_buttons=(DualSenseButton.DPAD_UP,),
            negative_buttons=(DualSenseButton.DPAD_DOWN,),
        ),
        ControllerBindingSettings(
            action=InputAction.ROTATE,
            axes=(DualSenseAxis.LEFT_STICK_X,),
            positive_buttons=(DualSenseButton.DPAD_RIGHT,),
            negative_buttons=(DualSenseButton.DPAD_LEFT,),
        ),
        ControllerBindingSettings(
            action=InputAction.SHOOT,
            positive_buttons=(DualSenseButton.CROSS, DualSenseButton.R1),
        ),
        ControllerBindingSettings(action=InputAction.PAUSE, positive_buttons=(DualSenseButton.OPTIONS,)),
    )


DEFAULT_INPUT_PLAYERS = (
    PlayerInputSettings(
        player_id=1,
        device=InputDeviceType.KEYBOARD,
        controller_slot=0,
        keyboard=(
            KeyBindingSettings(action=InputAction.MOVE, positive=("w",), negative=("s",)),
            KeyBindingSettings(action=InputAction.ROTATE, positive=("d",), negative=("a",)),
            KeyBindingSettings(action=InputAction.SHOOT, positive=("space",)),
            KeyBindingSettings(action=InputAction.PAUSE, positive=("escape",)),
        ),
        controller=_default_controller_bindings(),
    ),
    PlayerInputSettings(
        player_id=2,
        device=InputDeviceType.KEYBOARD,
        controller_slot=1,
        keyboard=(
            KeyBindingSettings(action=InputAction.MOVE, positive=("up",), negative=("down",)),
            KeyBindingSettings(action=InputAction.ROTATE, positive=("right",), negative=("left",)),
            KeyBindingSettings(action=InputAction.SHOOT, positive=("return",)),
            KeyBindingSettings(action=InputAction.PAUSE, positive=("p",)),
        ),
        controller=_default_controller_bindings(),
    ),
)


@dataclass(frozen=True)
class InputSettings:
    """Input configuration for all players."""

    controller_response: ControllerResponseSettings = field(default_factory=ControllerResponseSettings)
    players: Tuple[PlayerInputSettings, ...] = bounded(DEFAULT_INPUT_PLAYERS, minimum=1)

    def __post_init__(self) -> None:
        player_ids = [player.player_id for player in self.players]
        if len(player_ids) != len(set(player_ids)):
            raise ValueError(strings.SETTINGS_DUPLICATE_PLAYER_IDS.format(player_ids=player_ids))

        controller_slots = [
            player.controller_slot for player in self.players if player.device is InputDeviceType.CONTROLLER
        ]
        if len(controller_slots) != len(set(controller_slots)):
            raise ValueError(strings.INPUT_SHARED_CONTROLLER_SLOT.format(slots=controller_slots))
