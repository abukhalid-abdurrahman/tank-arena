"""One player's logical input: current state plus a private event channel."""

from typing import Callable, Dict, List, Mapping, Set

import strings
from input_system.actions import ActionType, InputAction, InputEvent, InputEventType
from input_system.axis_math import AXIS_MAX, AXIS_MIN, AXIS_REST

InputListener = Callable[[InputEvent], None]

# A button action counts as pressed from this value up. Bound buttons
# produce exactly 0 or 1, so the threshold only has to separate the two.
BUTTON_PRESS_THRESHOLD = 0.5

# Axis events are published only for changes at least this large. An
# analog stick drifts by tiny amounts every frame, and an event per drift
# would flood consumers without telling them anything useful.
AXIS_EVENT_THRESHOLD = 0.01

# Reaching one of these values is always published, even when the step
# is tiny. Consumers must reliably learn that a stick returned to rest or
# hit full deflection.
AXIS_LANDMARKS = (AXIS_MIN, AXIS_REST, AXIS_MAX)


class PlayerInput:
    """The only input interface gameplay code sees, one instance per player.

    Consumers can use two styles, and need both:

    * **Polling**: ``get_axis`` / ``is_pressed`` return the current value
      every frame, even if nothing changed. Continuous behavior such as
      driving needs this.
    * **Events**: ``subscribe`` delivers PRESSED / RELEASED / AXIS_CHANGED
      as they happen. One-shot reactions such as firing need this.

    Each player has their own PlayerInput and therefore their own
    listeners. Routing is structural: a listener subscribed to player 2
    can never receive player 1's events, and there is no shared queue
    from which one consumer could take another player's event.
    """

    def __init__(self, player_id: int) -> None:
        self._player_id = player_id
        self._values: Dict[InputAction, float] = {action: AXIS_REST for action in InputAction}
        self._published_axes: Dict[InputAction, float] = dict(self._values)
        self._listeners: List[InputListener] = []
        # Buttons held at the moment ``suppress_held_buttons`` was called.
        # They read as released until they are physically released.
        self._suppressed: Set[InputAction] = set()

    @property
    def player_id(self) -> int:
        return self._player_id

    # --- Polling ------------------------------------------------------------

    def get_axis(self, action: InputAction) -> float:
        """Current normalized value in [-1, 1] of an AXIS action."""
        _require_type(action, ActionType.AXIS)
        return self._values[action]

    def is_pressed(self, action: InputAction) -> bool:
        """Whether a BUTTON action is currently held."""
        _require_type(action, ActionType.BUTTON)
        return action not in self._suppressed and self._values[action] >= BUTTON_PRESS_THRESHOLD

    def suppress_held_buttons(self) -> None:
        """Make every button held right now read as released until it is let go.

        Used when control passes from a menu back to gameplay. The Fire
        button that confirmed "Resume" is still down on the next frame, and
        the weapon *polls* it: without this, one press would both close the
        menu and fire a shell. Pressing the button again works as usual.
        Axes are not affected: a held direction is a deliberate, continuous
        input, not a one-off press that could be "used twice".
        """
        self._suppressed = {
            action
            for action in InputAction
            if action.action_type is ActionType.BUTTON and self._values[action] >= BUTTON_PRESS_THRESHOLD
        }

    # --- Events ---------------------------------------------------------------

    def subscribe(self, listener: InputListener) -> None:
        if listener not in self._listeners:
            self._listeners.append(listener)

    def unsubscribe(self, listener: InputListener) -> None:
        if listener in self._listeners:
            self._listeners.remove(listener)

    @property
    def listener_count(self) -> int:
        """How many listeners are subscribed; lets a test prove that nobody leaks a subscription."""
        return len(self._listeners)

    # --- Fed by the InputSystem ----------------------------------------------

    def apply(self, values: Mapping[InputAction, float]) -> None:
        """Store this frame's values and publish events for what changed.

        Actions missing from ``values`` are treated as released or centered,
        so a device that disappears can never leave a button stuck "down".
        Actions are processed in enum order, so event order is deterministic.
        """
        for action in InputAction:
            new_value = values.get(action, AXIS_REST)
            if action.action_type is ActionType.BUTTON:
                self._apply_button(action, new_value)
            else:
                self._apply_axis(action, new_value)

    def _apply_button(self, action: InputAction, new_value: float) -> None:
        was_pressed = self._values[action] >= BUTTON_PRESS_THRESHOLD
        is_pressed = new_value >= BUTTON_PRESS_THRESHOLD
        self._values[action] = new_value
        if not is_pressed:
            self._suppressed.discard(action)
        if is_pressed != was_pressed:
            self._publish(action, InputEventType.PRESSED if is_pressed else InputEventType.RELEASED, new_value)

    def _apply_axis(self, action: InputAction, new_value: float) -> None:
        self._values[action] = new_value
        last_published = self._published_axes[action]
        if new_value == last_published:
            return
        reached_landmark = new_value in AXIS_LANDMARKS
        if reached_landmark or abs(new_value - last_published) >= AXIS_EVENT_THRESHOLD:
            self._published_axes[action] = new_value
            self._publish(action, InputEventType.AXIS_CHANGED, new_value)

    def _publish(self, action: InputAction, event_type: InputEventType, value: float) -> None:
        event = InputEvent(player_id=self._player_id, action=action, event_type=event_type, value=value)
        # Snapshot, so a listener may unsubscribe itself while handling the event.
        for listener in tuple(self._listeners):
            listener(event)


def _require_type(action: InputAction, expected: ActionType) -> None:
    if action.action_type is not expected:
        raise ValueError(
            strings.INPUT_WRONG_ACTION_TYPE.format(
                action=action.name, actual=action.action_type.name, expected=expected.name
            )
        )
