import pytest

from input_fakes import FakeJoystick, FakeJoystickPort
from input_system.devices.dualsense import ControllerRegistry, DualSenseController
from input_system.dualsense_layout import DualSenseAxis, DualSenseButton


@pytest.mark.parametrize(
    ("axis", "raw", "expected"),
    [
        (DualSenseAxis.LEFT_STICK_X, 0.5, 0.5),  # right is positive, as reported
        (DualSenseAxis.LEFT_STICK_Y, -1.0, 1.0),  # hardware: up = -1; normalized: up = +1
        (DualSenseAxis.RIGHT_STICK_Y, 0.4, -0.4),
        (DualSenseAxis.R2, -1.0, 0.0),  # released trigger
        (DualSenseAxis.L2, 1.0, 1.0),  # fully pulled trigger
        (DualSenseAxis.LEFT_STICK_X, 1.7, 1.0),  # out-of-range raw values are clamped
    ],
)
def test_controller_normalizes_physical_axes(axis, raw, expected):
    joystick = FakeJoystick(instance_id=1)
    joystick.raw_axes[axis.value] = raw

    assert DualSenseController(joystick).axis(axis) == pytest.approx(expected)


def test_controller_reads_buttons_through_layout():
    joystick = FakeJoystick(instance_id=1)
    joystick.held_buttons.add(DualSenseButton.CROSS.value)
    controller = DualSenseController(joystick)

    assert controller.is_pressed(DualSenseButton.CROSS)
    assert not controller.is_pressed(DualSenseButton.CIRCLE)


def test_missing_axes_and_buttons_read_as_rest():
    controller = DualSenseController(FakeJoystick(instance_id=1, axis_count=2, button_count=4))

    assert controller.axis(DualSenseAxis.R2) == 0.0
    assert not controller.is_pressed(DualSenseButton.DPAD_UP)


def make_registry():
    port = FakeJoystickPort()
    return port, ControllerRegistry(port.open)


def test_controllers_take_slots_in_connection_order():
    port, registry = make_registry()
    port.plug(0, FakeJoystick(instance_id=10))
    port.plug(1, FakeJoystick(instance_id=11))

    assert registry.connect(0) == 0
    assert registry.connect(1) == 1
    assert registry.controller_in_slot(1).instance_id == 11
    assert registry.controller_in_slot(2) is None


def test_disconnect_frees_only_that_slot_and_releases_device():
    port, registry = make_registry()
    first = port.plug(0, FakeJoystick(instance_id=10))
    port.plug(1, FakeJoystick(instance_id=11))
    registry.connect(0)
    registry.connect(1)

    assert registry.disconnect(10) == 0

    assert registry.controller_in_slot(0) is None
    assert registry.controller_in_slot(1).instance_id == 11
    assert first.released
    assert registry.connected_count == 1


def test_reconnected_controller_returns_to_its_free_slot():
    port, registry = make_registry()
    port.plug(0, FakeJoystick(instance_id=10))
    port.plug(1, FakeJoystick(instance_id=11))
    registry.connect(0)
    registry.connect(1)
    registry.disconnect(10)

    # SDL gives a reconnected controller a brand-new instance id.
    port.plug(0, FakeJoystick(instance_id=12))

    assert registry.connect(0) == 0
    assert registry.controller_in_slot(0).instance_id == 12


def test_duplicate_connection_report_keeps_the_same_slot():
    port, registry = make_registry()
    port.plug(0, FakeJoystick(instance_id=10))

    assert registry.connect(0) == registry.connect(0) == 0
    assert registry.connected_count == 1


def test_disconnecting_an_unknown_controller_is_ignored():
    _, registry = make_registry()

    assert registry.disconnect(99) is None
