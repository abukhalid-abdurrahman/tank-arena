"""Builds the InputSystem from settings: resolves key names and picks each player's source."""

from typing import Callable, Dict, List, Tuple

import pygame

import strings
from input_system.devices.dualsense import ControllerRegistry, JoystickOpener
from input_system.devices.keyboard import KeyboardDevice, KeyStateProvider
from input_system.input_sources import ControllerSource, InputSource, KeyBinding, KeyboardSource
from input_system.input_system import InputSystem, PlayerInputBinding
from input_system.player_input import PlayerInput
from settings import InputDeviceType, InputSettings, KeyBindingSettings, PlayerInputSettings

KeyCodeResolver = Callable[[str], int]


class InputConfigurationError(Exception):
    """Raised when bindings cannot be resolved, e.g. an unknown key name."""


def build_input_system(
    settings: InputSettings,
    key_code_resolver: KeyCodeResolver = pygame.key.key_code,
    key_state_provider: KeyStateProvider = pygame.key.get_pressed,
    open_joystick: JoystickOpener = pygame.joystick.Joystick,
) -> InputSystem:
    """Assemble devices, sources and per-player inputs.

    The pygame functions are default arguments, so tests pass fakes and
    the whole input pipeline runs without a window or a real controller.
    Must be called after ``pygame.init()``, which resolving key names needs.
    """
    keyboard = KeyboardDevice(key_state_provider)
    controllers = ControllerRegistry(open_joystick)
    key_bindings = {player.player_id: _resolve_keys(player, key_code_resolver) for player in settings.players}
    _reject_shared_keys(settings, key_bindings)

    def source_for(player: PlayerInputSettings) -> InputSource:
        if player.device is InputDeviceType.CONTROLLER:
            return ControllerSource(controllers, player.controller_slot, player.controller, settings.controller_response)
        return KeyboardSource(keyboard, key_bindings[player.player_id])

    players = [
        PlayerInputBinding(player_input=PlayerInput(player.player_id), source=source_for(player))
        for player in settings.players
    ]
    return InputSystem(keyboard, controllers, players)


def _resolve_keys(player: PlayerInputSettings, key_code_resolver: KeyCodeResolver) -> List[KeyBinding]:
    def resolve(binding: KeyBindingSettings, key_name: str) -> int:
        try:
            return key_code_resolver(key_name)
        except ValueError as error:
            raise InputConfigurationError(
                strings.INPUT_UNKNOWN_KEY.format(
                    player_id=player.player_id, key_name=key_name, action=binding.action.name
                )
            ) from error

    return [
        KeyBinding(
            action=binding.action,
            positive=tuple(resolve(binding, name) for name in binding.positive),
            negative=tuple(resolve(binding, name) for name in binding.negative),
        )
        for binding in player.keyboard
    ]


def _reject_shared_keys(settings: InputSettings, key_bindings: Dict[int, List[KeyBinding]]) -> None:
    """Fail if two keyboard players share a key: one key press would drive both tanks.

    Checked on resolved key codes, so "W" and "w" count as the same key.
    """
    owners: Dict[int, Tuple[int, str]] = {}
    for player in settings.players:
        if player.device is not InputDeviceType.KEYBOARD:
            continue
        # Resolved bindings keep the order of the settings, so names and codes line up.
        for binding_settings, binding in zip(player.keyboard, key_bindings[player.player_id]):
            key_names = (*binding_settings.positive, *binding_settings.negative)
            key_codes = (*binding.positive, *binding.negative)
            for key_name, key_code in zip(key_names, key_codes):
                previous_owner = owners.setdefault(key_code, (player.player_id, key_name))
                if previous_owner[0] != player.player_id:
                    raise InputConfigurationError(
                        strings.INPUT_KEY_SHARED.format(
                            key_name=key_name, first=previous_owner[0], second=player.player_id
                        )
                    )
