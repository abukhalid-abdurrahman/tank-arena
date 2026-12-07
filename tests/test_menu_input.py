"""Player input -> menu commands: one command per push, from keyboard and DualSense alike."""

import pytest

from input_fakes import CONTROLLER, KEYBOARD, InputRig
from input_system.actions import InputAction, InputEvent, InputEventType
from input_system.dualsense_layout import DualSenseAxis, DualSenseButton
from ui.menu import MenuCommand
from ui.menu_input import MenuInputTranslator

PRESSED, RELEASED, AXIS = InputEventType.PRESSED, InputEventType.RELEASED, InputEventType.AXIS_CHANGED


def event(action, event_type, value=1.0, player_id=1):
    return InputEvent(player_id, action, event_type, value)


def axis(action, value, player_id=1):
    return event(action, AXIS, value, player_id)


@pytest.mark.parametrize(
    "incoming, command",
    [
        (event(InputAction.SHOOT, PRESSED), MenuCommand.CONFIRM),
        (event(InputAction.PAUSE, PRESSED), MenuCommand.BACK),
        (event(InputAction.SHOOT, RELEASED, 0.0), None),
        (axis(InputAction.MOVE, 1.0), MenuCommand.UP),
        (axis(InputAction.MOVE, -1.0), MenuCommand.DOWN),
        (axis(InputAction.ROTATE, -1.0), MenuCommand.LEFT),
        (axis(InputAction.ROTATE, 1.0), MenuCommand.RIGHT),
        (axis(InputAction.MOVE, 0.2), None),
    ],
    ids=["fire confirms", "pause goes back", "a release does nothing", "up", "down", "left", "right", "small push"],
)
def test_each_player_action_means_one_menu_command(incoming, command):
    assert MenuInputTranslator().translate(incoming) is command


def test_holding_a_direction_moves_once_not_every_frame():
    translator = MenuInputTranslator()

    commands = [translator.translate(axis(InputAction.MOVE, value)) for value in (0.6, 0.8, 1.0, 1.0, 0.9)]

    assert commands == [MenuCommand.UP, None, None, None, None]


def test_a_direction_rearms_only_after_returning_near_the_center():
    translator = MenuInputTranslator()
    translator.translate(axis(InputAction.MOVE, 1.0))

    # 0.4 is between the thresholds: still "held", so pushing again is no new command.
    assert translator.translate(axis(InputAction.MOVE, 0.4)) is None
    assert translator.translate(axis(InputAction.MOVE, 1.0)) is None
    translator.translate(axis(InputAction.MOVE, 0.0))
    assert translator.translate(axis(InputAction.MOVE, 1.0)) is MenuCommand.UP


def test_flipping_straight_to_the_other_direction_counts():
    translator = MenuInputTranslator()
    translator.translate(axis(InputAction.MOVE, 1.0))

    assert translator.translate(axis(InputAction.MOVE, -1.0)) is MenuCommand.DOWN


def test_players_and_axes_are_tracked_independently():
    translator = MenuInputTranslator()
    translator.translate(axis(InputAction.MOVE, 1.0, player_id=1))

    assert translator.translate(axis(InputAction.MOVE, 1.0, player_id=2)) is MenuCommand.UP
    assert translator.translate(axis(InputAction.ROTATE, 1.0, player_id=1)) is MenuCommand.RIGHT


# --- Through the real input pipeline: physical devices -> PlayerInput -> commands --------


class MenuRig(InputRig):
    """A real InputSystem whose events are translated, recording each player's menu commands."""

    def __init__(self, devices):
        super().__init__(devices)
        self.translator = MenuInputTranslator()
        self.commands = []
        for player_id in (1, 2):
            self.player(player_id).subscribe(self._translate)

    def _translate(self, incoming):
        command = self.translator.translate(incoming)
        if command is not None:
            self.commands.append((incoming.player_id, command))


def test_keyboard_navigation_with_the_players_own_keys():
    rig = MenuRig((KEYBOARD, KEYBOARD))

    for keys in (("s",), (), ("down",), (), ("space",), (), ("return",), (), ("escape",)):
        rig.keyboard.held.clear()
        rig.keyboard.press(*keys)
        rig.frame()

    assert rig.commands == [
        (1, MenuCommand.DOWN),
        (2, MenuCommand.DOWN),
        (1, MenuCommand.CONFIRM),
        (2, MenuCommand.CONFIRM),
        (1, MenuCommand.BACK),
    ]


def test_a_held_key_moves_the_selection_once():
    rig = MenuRig((KEYBOARD, KEYBOARD))
    rig.keyboard.press("s")

    for _ in range(30):
        rig.frame()

    assert rig.commands == [(1, MenuCommand.DOWN)]


def test_dualsense_navigation_with_dpad_stick_cross_and_options():
    rig = MenuRig((CONTROLLER, KEYBOARD))
    pad = rig.plug_controller(device_index=0, instance_id=10)

    def hold(buttons=(), stick_y=0.0):
        pad.held_buttons = {button.value for button in buttons}
        pad.raw_axes[DualSenseAxis.LEFT_STICK_Y.value] = stick_y
        rig.frame()

    hold([DualSenseButton.DPAD_DOWN])
    hold()
    hold(stick_y=-1.0)  # stick pushed up
    hold()
    hold([DualSenseButton.CROSS])
    hold()
    hold([DualSenseButton.OPTIONS])

    assert rig.commands == [(1, MenuCommand.DOWN), (1, MenuCommand.UP), (1, MenuCommand.CONFIRM), (1, MenuCommand.BACK)]
