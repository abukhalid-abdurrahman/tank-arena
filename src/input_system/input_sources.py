"""Input sources: one player's bindings applied to one device.

A source answers a single question every frame: "what is each bound
action's value right now?". This is where physical inputs become logical
values. Everything above (PlayerInput, consumers) sees only actions.
"""

from dataclasses import dataclass
from typing import Dict, Protocol, Sequence, Tuple

from input_system.actions import InputAction
from input_system.axis_math import AXIS_REST, digital_axis, shape_analog, strongest
from input_system.devices.dualsense import ControllerRegistry, DualSenseController
from input_system.devices.keyboard import KeyboardDevice
from settings import ControllerBindingSettings, ControllerResponseSettings

ActionValues = Dict[InputAction, float]


class InputSource(Protocol):
    def read(self) -> ActionValues:
        """Current value of every action this source has a binding for."""


@dataclass(frozen=True)
class KeyBinding:
    """Keyboard binding with key names already resolved to pygame key codes."""

    action: InputAction
    positive: Tuple[int, ...]
    negative: Tuple[int, ...] = ()


class KeyboardSource:
    """Reads one player's keys from the shared keyboard.

    Several KeyboardSources can read the same KeyboardDevice. Each only
    looks at its own keys, so players on one keyboard never interfere.
    """

    def __init__(self, keyboard: KeyboardDevice, bindings: Sequence[KeyBinding]) -> None:
        self._keyboard = keyboard
        self._bindings = tuple(bindings)

    def read(self) -> ActionValues:
        return {binding.action: self._read_binding(binding) for binding in self._bindings}

    def _read_binding(self, binding: KeyBinding) -> float:
        return digital_axis(
            positive_pressed=any(self._keyboard.is_pressed(key) for key in binding.positive),
            negative_pressed=any(self._keyboard.is_pressed(key) for key in binding.negative),
        )


class ControllerSource:
    """Reads one player's bindings from whichever controller occupies their slot.

    The controller is looked up every frame instead of being stored, so
    disconnection and reconnection need no special handling here. An
    empty slot reads as "nothing held", which releases every button and
    centers every axis.
    """

    def __init__(
        self,
        registry: ControllerRegistry,
        slot: int,
        bindings: Sequence[ControllerBindingSettings],
        response: ControllerResponseSettings,
    ) -> None:
        self._registry = registry
        self._slot = slot
        self._bindings = tuple(bindings)
        self._response = response

    def read(self) -> ActionValues:
        controller = self._registry.controller_in_slot(self._slot)
        if controller is None:
            return {binding.action: AXIS_REST for binding in self._bindings}
        return {binding.action: self._read_binding(controller, binding) for binding in self._bindings}

    def _read_binding(self, controller: DualSenseController, binding: ControllerBindingSettings) -> float:
        buttons_value = digital_axis(
            positive_pressed=any(controller.is_pressed(button) for button in binding.positive_buttons),
            negative_pressed=any(controller.is_pressed(button) for button in binding.negative_buttons),
        )
        stick_values = (
            shape_analog(controller.axis(axis), self._response.dead_zone, self._response.sensitivity)
            for axis in binding.axes
        )
        return strongest((buttons_value, *stick_values))
