"""Turns players' logical input events into menu commands.

The input system stays the only place that knows keys and controller
buttons. Menus reuse the players' existing actions, so every binding a
player already has (keyboard or DualSense) works in the menus too:

==========  ==========================  =====================================
command     from                        default bindings (P1 / P2 / pad)
==========  ==========================  =====================================
UP / DOWN   MOVE axis +1 / -1           W S / Up Down / stick, D-pad
LEFT/RIGHT  ROTATE axis -1 / +1         A D / Left Right / stick, D-pad
CONFIRM     SHOOT pressed               Space / Return / Cross, R1
BACK        PAUSE pressed               Escape / P / Options
==========  ==========================  =====================================

An axis gives exactly one command per push: it fires when the axis is
pushed past ``AXIS_PRESS`` and re-arms only after it returns below
``AXIS_RELEASE`` (or is pushed the other way). Holding a stick or a key
therefore moves the selection once, not once per frame, and the gap
between the two thresholds stops a stick resting near the threshold from
flickering.
"""

from typing import Dict, Mapping, Optional, Tuple

from input_system.actions import InputAction, InputEvent, InputEventType
from ui.menu import MenuCommand

AXIS_PRESS = 0.5
AXIS_RELEASE = 0.3

BUTTON_COMMANDS: Mapping[InputAction, MenuCommand] = {
    InputAction.SHOOT: MenuCommand.CONFIRM,
    InputAction.PAUSE: MenuCommand.BACK,
}

# axis -> (command for the negative direction, command for the positive direction)
AXIS_COMMANDS: Mapping[InputAction, Tuple[MenuCommand, MenuCommand]] = {
    InputAction.MOVE: (MenuCommand.DOWN, MenuCommand.UP),
    InputAction.ROTATE: (MenuCommand.LEFT, MenuCommand.RIGHT),
}

NEGATIVE, NEUTRAL, POSITIVE = -1, 0, 1


class MenuInputTranslator:
    """Stateful only for axes: it remembers, per player and axis, which direction is being held."""

    def __init__(self) -> None:
        self._held: Dict[Tuple[int, InputAction], int] = {}

    def translate(self, event: InputEvent) -> Optional[MenuCommand]:
        """The menu command ``event`` means, or None (a release, a small stick movement, an unmapped action)."""
        if event.event_type is InputEventType.PRESSED:
            return BUTTON_COMMANDS.get(event.action)
        if event.event_type is InputEventType.AXIS_CHANGED and event.action in AXIS_COMMANDS:
            return self._translate_axis(event)
        return None

    def _translate_axis(self, event: InputEvent) -> Optional[MenuCommand]:
        key = (event.player_id, event.action)
        held = self._held.get(key, NEUTRAL)
        direction = _direction(event.value, held)
        self._held[key] = direction
        if direction == NEUTRAL or direction == held:
            return None
        negative, positive = AXIS_COMMANDS[event.action]
        return positive if direction == POSITIVE else negative


def _direction(value: float, held: int) -> int:
    if value >= AXIS_PRESS:
        return POSITIVE
    if value <= -AXIS_PRESS:
        return NEGATIVE
    if abs(value) < AXIS_RELEASE:
        return NEUTRAL
    return held  # between the thresholds: keep what was held
