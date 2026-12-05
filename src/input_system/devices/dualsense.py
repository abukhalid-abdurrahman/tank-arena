"""DualSense controllers: reading one controller and tracking which are connected."""

import logging
from typing import Callable, List, Optional, Protocol

import strings
from input_system.axis_math import AXIS_REST, clamp_axis
from input_system.dualsense_layout import DualSenseAxis, DualSenseButton

logger = logging.getLogger(__name__)

# Triggers rest at -1 and reach +1 when fully pulled; mapping that to [0, 1]
# makes "not touched" mean 0, like every other input.
TRIGGER_OFFSET = 1.0
TRIGGER_RANGE = 2.0


class JoystickLike(Protocol):
    """The subset of ``pygame.joystick.JoystickType`` used here; tests provide fakes."""

    def get_instance_id(self) -> int: ...

    def get_name(self) -> str: ...

    def get_numaxes(self) -> int: ...

    def get_numbuttons(self) -> int: ...

    def get_axis(self, axis_index: int) -> float: ...

    def get_button(self, button_index: int) -> bool: ...

    def quit(self) -> None: ...


class DualSenseController:
    """One connected DualSense, read through its layout instead of raw indices.

    Normalization done here, so nothing above this class needs to know it:

    * vertical stick axes are flipped so that *up* is positive (the hardware
      reports up as -1),
    * triggers are mapped from [-1, 1] to [0, 1],
    * a missing axis or button (a different driver or model) reads as rest.
    """

    def __init__(self, joystick: JoystickLike) -> None:
        self._joystick = joystick

    @property
    def instance_id(self) -> int:
        return self._joystick.get_instance_id()

    @property
    def name(self) -> str:
        return self._joystick.get_name()

    def axis(self, axis: DualSenseAxis) -> float:
        if axis.value >= self._joystick.get_numaxes():
            return AXIS_REST
        raw = clamp_axis(self._joystick.get_axis(axis.value))
        if axis.is_trigger:
            return (raw + TRIGGER_OFFSET) / TRIGGER_RANGE
        return -raw if axis.is_vertical else raw

    def is_pressed(self, button: DualSenseButton) -> bool:
        if button.value >= self._joystick.get_numbuttons():
            return False
        return bool(self._joystick.get_button(button.value))

    def release(self) -> None:
        self._joystick.quit()


JoystickOpener = Callable[[int], JoystickLike]


class ControllerRegistry:
    """Tracks connected controllers in numbered *slots*.

    Players are bound to a slot ("the second controller"), not to a
    hardware id, because ids change every time a controller is plugged in.

    * A new controller takes the lowest free slot.
    * A disconnected controller frees its slot. The player assigned to
      that slot reads neutral input until a controller reconnects.
    * A reconnecting controller fills the freed slot, so it goes back to
      the same player.
    """

    def __init__(self, open_joystick: JoystickOpener) -> None:
        self._open_joystick = open_joystick
        self._slots: List[Optional[DualSenseController]] = []

    def connect(self, device_index: int) -> int:
        """Open the device reported by JOYDEVICEADDED and return its slot."""
        controller = DualSenseController(self._open_joystick(device_index))
        existing_slot = self._slot_of(controller.instance_id)
        if existing_slot is not None:
            return existing_slot

        slot = self._first_free_slot()
        self._slots[slot] = controller
        logger.info(
            strings.LOG_CONTROLLER_CONNECTED.format(
                name=controller.name, instance_id=controller.instance_id, slot=slot
            )
        )
        return slot

    def disconnect(self, instance_id: int) -> Optional[int]:
        """Forget the controller reported by JOYDEVICEREMOVED; return the slot it freed."""
        slot = self._slot_of(instance_id)
        if slot is None:
            return None
        controller = self._slots[slot]
        if controller is not None:
            controller.release()
        self._slots[slot] = None
        logger.info(strings.LOG_CONTROLLER_DISCONNECTED.format(instance_id=instance_id, slot=slot))
        return slot

    def controller_in_slot(self, slot: int) -> Optional[DualSenseController]:
        return self._slots[slot] if slot < len(self._slots) else None

    @property
    def connected_count(self) -> int:
        return sum(controller is not None for controller in self._slots)

    def _slot_of(self, instance_id: int) -> Optional[int]:
        for slot, controller in enumerate(self._slots):
            if controller is not None and controller.instance_id == instance_id:
                return slot
        return None

    def _first_free_slot(self) -> int:
        for slot, controller in enumerate(self._slots):
            if controller is None:
                return slot
        self._slots.append(None)
        return len(self._slots) - 1
