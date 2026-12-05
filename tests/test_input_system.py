"""The whole input pipeline: settings -> factory -> InputSystem -> PlayerInput, with fake devices."""

import dataclasses
import logging

import pygame
import pytest

from components.input_diagnostics_component import InputDiagnosticsComponent
from game_objects.game_object import GameObject
from input_fakes import FakeJoystick, FakeJoystickPort, FakeKeyboard, resolve_key
from input_system.actions import InputAction, InputEventType
from input_system.dualsense_layout import DualSenseAxis, DualSenseButton
from input_system.input_factory import InputConfigurationError, build_input_system
from settings import InputDeviceType, InputSettings, KeyBindingSettings
from settings.input_settings import DEFAULT_INPUT_PLAYERS

MOVE, ROTATE, SHOOT = InputAction.MOVE, InputAction.ROTATE, InputAction.SHOOT
KEYBOARD, CONTROLLER = InputDeviceType.KEYBOARD, InputDeviceType.CONTROLLER


class InputRig:
    """An InputSystem wired to a fake keyboard and fake joystick port."""

    def __init__(self, devices=(KEYBOARD, KEYBOARD), players=DEFAULT_INPUT_PLAYERS):
        configured = tuple(
            dataclasses.replace(player, device=device, controller_slot=slot)
            for slot, (player, device) in enumerate(zip(players, devices))
        )
        self.keyboard = FakeKeyboard()
        self.port = FakeJoystickPort()
        self.system = build_input_system(
            InputSettings(players=configured),
            key_code_resolver=resolve_key,
            key_state_provider=self.keyboard.state,
            open_joystick=self.port.open,
        )
        self.events = {player.player_id: [] for player in configured}
        for player_id, events in self.events.items():
            self.system.player(player_id).subscribe(events.append)

    def plug_controller(self, device_index, instance_id):
        joystick = self.port.plug(device_index, FakeJoystick(instance_id))
        self.system.handle_event(pygame.event.Event(pygame.JOYDEVICEADDED, device_index=device_index))
        return joystick

    def unplug_controller(self, instance_id):
        self.system.handle_event(pygame.event.Event(pygame.JOYDEVICEREMOVED, instance_id=instance_id))

    def frame(self):
        self.system.update()

    def player(self, player_id):
        return self.system.player(player_id)


def push_stick_up(joystick):
    joystick.raw_axes[DualSenseAxis.LEFT_STICK_Y.value] = -1.0


def test_both_players_share_the_keyboard_simultaneously():
    rig = InputRig()
    rig.keyboard.press("w", "a", "up", "return")

    rig.frame()

    assert (rig.player(1).get_axis(MOVE), rig.player(1).get_axis(ROTATE)) == (1.0, -1.0)
    assert rig.player(2).get_axis(MOVE) == 1.0
    assert rig.player(2).is_pressed(SHOOT) and not rig.player(1).is_pressed(SHOOT)


def test_events_are_routed_only_to_the_owning_player():
    rig = InputRig()
    rig.keyboard.press("space")

    rig.frame()

    assert [(event.player_id, event.action, event.event_type) for event in rig.events[1]] == [
        (1, SHOOT, InputEventType.PRESSED)
    ]
    assert rig.events[2] == []


def test_one_players_release_does_not_affect_the_other():
    rig = InputRig()
    rig.keyboard.press("w", "up")
    rig.frame()

    rig.keyboard.release("w")
    rig.frame()

    assert rig.player(1).get_axis(MOVE) == 0.0
    assert rig.player(2).get_axis(MOVE) == 1.0


@pytest.mark.parametrize(
    "devices",
    [(KEYBOARD, CONTROLLER), (CONTROLLER, KEYBOARD), (KEYBOARD, KEYBOARD), (CONTROLLER, CONTROLLER)],
    ids=["P1 keyboard, P2 controller", "P1 controller, P2 keyboard", "both keyboard", "both controllers"],
)
def test_every_device_assignment_drives_the_right_player(devices):
    rig = InputRig(devices=devices)
    # InputRig gives player N controller slot N-1, so controller 0 is player 1's.
    controllers = [
        rig.plug_controller(device_index=0, instance_id=100),
        rig.plug_controller(device_index=1, instance_id=101),
    ]
    player_one_device, player_two_device = devices

    # Player 1 drives forward and player 2 shoots, each on their own device.
    if player_one_device is KEYBOARD:
        rig.keyboard.press("w")
    else:
        push_stick_up(controllers[0])
    if player_two_device is KEYBOARD:
        rig.keyboard.press("return")
    else:
        controllers[1].held_buttons.add(DualSenseButton.CROSS.value)
    rig.frame()

    assert rig.player(1).get_axis(MOVE) == 1.0
    assert not rig.player(1).is_pressed(SHOOT)
    assert rig.player(2).get_axis(MOVE) == 0.0
    assert rig.player(2).is_pressed(SHOOT)


def test_two_controllers_are_independent():
    rig = InputRig(devices=(CONTROLLER, CONTROLLER))
    first = rig.plug_controller(device_index=0, instance_id=100)
    rig.plug_controller(device_index=1, instance_id=101)

    first.raw_axes[DualSenseAxis.LEFT_STICK_X.value] = 1.0
    rig.frame()

    assert rig.player(1).get_axis(ROTATE) == 1.0
    assert rig.player(2).get_axis(ROTATE) == 0.0


def test_controller_disconnect_releases_input_and_reconnect_restores_it():
    rig = InputRig(devices=(CONTROLLER, KEYBOARD))
    controller = rig.plug_controller(device_index=0, instance_id=100)
    controller.held_buttons.add(DualSenseButton.R1.value)
    push_stick_up(controller)
    rig.frame()
    rig.events[1].clear()

    rig.unplug_controller(instance_id=100)
    rig.frame()

    assert {(event.action, event.event_type) for event in rig.events[1]} == {
        (MOVE, InputEventType.AXIS_CHANGED),
        (SHOOT, InputEventType.RELEASED),
    }
    assert rig.player(1).get_axis(MOVE) == 0.0

    reconnected = rig.plug_controller(device_index=0, instance_id=200)
    push_stick_up(reconnected)
    rig.frame()

    assert rig.player(1).get_axis(MOVE) == 1.0


def test_non_device_events_are_ignored():
    rig = InputRig()

    rig.system.handle_event(pygame.event.Event(pygame.KEYDOWN, key=1))
    rig.frame()

    assert rig.events == {1: [], 2: []}


def test_unknown_player_lookup_fails_clearly():
    with pytest.raises(LookupError, match="player 9"):
        InputRig().player(9)


def test_unknown_key_name_is_a_configuration_error():
    broken = dataclasses.replace(
        DEFAULT_INPUT_PLAYERS[0], keyboard=(KeyBindingSettings(action=SHOOT, positive=("hyperspace",)),)
    )

    with pytest.raises(InputConfigurationError, match="hyperspace"):
        InputRig(players=(broken, DEFAULT_INPUT_PLAYERS[1]))


def test_key_shared_by_two_keyboard_players_is_rejected():
    stealing = dataclasses.replace(
        DEFAULT_INPUT_PLAYERS[1], keyboard=(KeyBindingSettings(action=SHOOT, positive=("SPACE",)),)
    )

    with pytest.raises(InputConfigurationError, match="player 1 and player 2"):
        InputRig(players=(DEFAULT_INPUT_PLAYERS[0], stealing))


def test_shared_key_is_fine_when_one_player_uses_a_controller():
    stealing = dataclasses.replace(
        DEFAULT_INPUT_PLAYERS[1], keyboard=(KeyBindingSettings(action=SHOOT, positive=("space",)),)
    )

    InputRig(devices=(KEYBOARD, CONTROLLER), players=(DEFAULT_INPUT_PLAYERS[0], stealing))


def test_diagnostics_component_logs_own_player_and_stops_after_destroy(caplog):
    rig = InputRig()
    tank = GameObject()
    tank.add_component(InputDiagnosticsComponent(rig.player(2)))
    caplog.set_level(logging.INFO)

    rig.keyboard.press("space", "return")
    rig.frame()
    tank.destroy()
    rig.keyboard.release("return")
    rig.frame()

    logged = [record.getMessage() for record in caplog.records if "Player" in record.getMessage()]
    assert logged == ["Player 2: SHOOT PRESSED +1.00"]
