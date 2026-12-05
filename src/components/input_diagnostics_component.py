"""Temporary input consumer that logs a player's logical input events."""

import logging

import strings
from components.component import Component
from input_system.actions import InputEvent
from input_system.player_input import PlayerInput

logger = logging.getLogger(__name__)


class InputDiagnosticsComponent(Component):
    """Logs every input event of the player that owns this object.

    It exists to show, before any movement code exists, that input reaches
    the right tank. It also shows the pattern future components (movement,
    weapon) will follow:

    * it depends only on ``PlayerInput``, never on keyboards or controllers,
    * it subscribes when attached and unsubscribes when its object is
      destroyed, so a destroyed tank never keeps reacting to input.

    Remove it from the Battle scene once real input consumers exist.
    """

    def __init__(self, player_input: PlayerInput) -> None:
        super().__init__()
        self._player_input = player_input

    def on_attach(self) -> None:
        self._player_input.subscribe(self._log_event)

    def on_destroy(self) -> None:
        self._player_input.unsubscribe(self._log_event)

    def _log_event(self, event: InputEvent) -> None:
        logger.info(
            strings.LOG_INPUT_EVENT.format(
                player_id=event.player_id,
                action=event.action.name,
                event_type=event.event_type.name,
                value=event.value,
            )
        )
