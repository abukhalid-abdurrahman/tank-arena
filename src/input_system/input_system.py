"""The InputSystem: owns the physical devices and feeds every player's logical input."""

from dataclasses import dataclass
from typing import Callable, Dict, Sequence

import pygame

import strings
from input_system.devices.dualsense import ControllerRegistry
from input_system.devices.keyboard import KeyboardDevice
from input_system.input_sources import InputSource
from input_system.player_input import PlayerInput


@dataclass(frozen=True)
class PlayerInputBinding:
    """Connects one player's logical input to the source that produces it."""

    player_input: PlayerInput
    source: InputSource


class InputSystem:
    """Turns physical input into per-player logical input, once per frame.

    Frame protocol, driven by the game loop:

    1. ``handle_event`` for every pygame event. Only device connections
       matter here; the loop never inspects keys or buttons itself.
    2. ``update`` once: poll the keyboard, then let each player's source
       compute action values and hand them to that player's PlayerInput,
       which publishes events.

    State is polled rather than built from key events. Polling cannot
    miss a key release, and it treats held keys, two players on one
    keyboard and analog sticks the same way.
    """

    def __init__(
        self,
        keyboard: KeyboardDevice,
        controllers: ControllerRegistry,
        players: Sequence[PlayerInputBinding],
    ) -> None:
        self._keyboard = keyboard
        self._controllers = controllers
        self._players = tuple(players)
        self._players_by_id: Dict[int, PlayerInput] = {
            binding.player_input.player_id: binding.player_input for binding in self._players
        }
        # Declarative dispatch: event type -> handler. Every other event is ignored.
        self._device_event_handlers: Dict[int, Callable[[pygame.event.Event], object]] = {
            pygame.JOYDEVICEADDED: lambda event: self._controllers.connect(event.device_index),
            pygame.JOYDEVICEREMOVED: lambda event: self._controllers.disconnect(event.instance_id),
        }

    def player(self, player_id: int) -> PlayerInput:
        """The logical input of ``player_id``, the handle consumers keep."""
        try:
            return self._players_by_id[player_id]
        except KeyError as error:
            raise LookupError(strings.INPUT_UNKNOWN_PLAYER.format(player_id=player_id)) from error

    def handle_event(self, event: pygame.event.Event) -> None:
        # SDL also reports controllers that are already plugged in at startup
        # as JOYDEVICEADDED, so this one path covers startup and hot-plugging.
        handler = self._device_event_handlers.get(event.type)
        if handler is not None:
            handler(event)

    def update(self) -> None:
        self._keyboard.poll()
        for binding in self._players:
            binding.player_input.apply(binding.source.read())
