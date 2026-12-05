import pytest

from input_fakes import KEY_CODES, FakeJoystick, FakeJoystickPort, FakeKeyboard
from input_system.actions import InputAction
from input_system.devices.dualsense import ControllerRegistry
from input_system.devices.keyboard import KeyboardDevice
from input_system.dualsense_layout import DualSenseAxis, DualSenseButton
from input_system.input_sources import ControllerSource, KeyBinding, KeyboardSource
from settings import ControllerResponseSettings
from settings.input_settings import DEFAULT_INPUT_PLAYERS

WASD_BINDINGS = [
    KeyBinding(InputAction.MOVE, positive=(KEY_CODES["w"],), negative=(KEY_CODES["s"],)),
    KeyBinding(InputAction.ROTATE, positive=(KEY_CODES["d"],), negative=(KEY_CODES["a"],)),
    KeyBinding(InputAction.SHOOT, positive=(KEY_CODES["space"], KEY_CODES["q"])),
]


def keyboard_source(*held_keys):
    fake = FakeKeyboard()
    fake.press(*held_keys)
    device = KeyboardDevice(fake.state)
    device.poll()
    return KeyboardSource(device, WASD_BINDINGS)


@pytest.mark.parametrize(
    ("held_keys", "expected"),
    [
        ((), {InputAction.MOVE: 0.0, InputAction.ROTATE: 0.0, InputAction.SHOOT: 0.0}),
        (("w",), {InputAction.MOVE: 1.0, InputAction.ROTATE: 0.0, InputAction.SHOOT: 0.0}),
        (("s",), {InputAction.MOVE: -1.0, InputAction.ROTATE: 0.0, InputAction.SHOOT: 0.0}),
        (("a",), {InputAction.MOVE: 0.0, InputAction.ROTATE: -1.0, InputAction.SHOOT: 0.0}),
        (("w", "d", "space"), {InputAction.MOVE: 1.0, InputAction.ROTATE: 1.0, InputAction.SHOOT: 1.0}),
        (("w", "s"), {InputAction.MOVE: 0.0, InputAction.ROTATE: 0.0, InputAction.SHOOT: 0.0}),
        (("a", "d", "q"), {InputAction.MOVE: 0.0, InputAction.ROTATE: 0.0, InputAction.SHOOT: 1.0}),
    ],
    ids=["nothing", "forward", "backward", "rotate left", "forward+right+shoot",
         "opposite moves cancel", "opposite rotations cancel, second shoot key"],
)
def test_keyboard_keys_map_to_action_values(held_keys, expected):
    assert keyboard_source(*held_keys).read() == expected


CONTROLLER_BINDINGS = DEFAULT_INPUT_PLAYERS[0].controller
RESPONSE = ControllerResponseSettings(dead_zone=0.2, sensitivity=1.0)


def controller_source(joystick=None, slot=0):
    port = FakeJoystickPort()
    registry = ControllerRegistry(port.open)
    if joystick is not None:
        port.plug(0, joystick)
        registry.connect(0)
    return ControllerSource(registry, slot, CONTROLLER_BINDINGS, RESPONSE)


@pytest.mark.parametrize(
    ("raw_axes", "held_buttons", "action", "expected"),
    [
        ({}, set(), InputAction.MOVE, 0.0),
        ({DualSenseAxis.LEFT_STICK_Y.value: -1.0}, set(), InputAction.MOVE, 1.0),  # stick fully up
        ({DualSenseAxis.LEFT_STICK_Y.value: 0.6}, set(), InputAction.MOVE, -0.5),  # half down, rescaled
        ({DualSenseAxis.LEFT_STICK_Y.value: 0.1}, set(), InputAction.MOVE, 0.0),  # inside dead zone
        ({DualSenseAxis.LEFT_STICK_X.value: -1.0}, set(), InputAction.ROTATE, -1.0),
        ({}, {DualSenseButton.DPAD_RIGHT.value}, InputAction.ROTATE, 1.0),
        ({DualSenseAxis.LEFT_STICK_X.value: -0.6}, {DualSenseButton.DPAD_RIGHT.value}, InputAction.ROTATE, 1.0),
        ({}, {DualSenseButton.R1.value}, InputAction.SHOOT, 1.0),
    ],
    ids=["rest", "stick up", "stick half down", "stick noise", "stick left", "dpad right",
         "dpad beats weaker stick", "R1 shoots"],
)
def test_controller_inputs_map_to_action_values(raw_axes, held_buttons, action, expected):
    joystick = FakeJoystick(instance_id=1)
    joystick.raw_axes.update(raw_axes)
    joystick.held_buttons.update(held_buttons)

    assert controller_source(joystick).read()[action] == pytest.approx(expected)


def test_empty_controller_slot_reads_as_neutral_input():
    values = controller_source(joystick=None).read()

    assert values == {InputAction.MOVE: 0.0, InputAction.ROTATE: 0.0, InputAction.SHOOT: 0.0}


def test_keyboard_and_controller_produce_identical_axis_meaning():
    joystick = FakeJoystick(instance_id=1)
    joystick.raw_axes[DualSenseAxis.LEFT_STICK_Y.value] = -1.0

    from_keyboard = keyboard_source("w").read()[InputAction.MOVE]
    from_controller = controller_source(joystick).read()[InputAction.MOVE]

    assert from_keyboard == from_controller == 1.0
