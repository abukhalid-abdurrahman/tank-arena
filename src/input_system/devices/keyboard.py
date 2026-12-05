"""The keyboard as a polled physical device."""

from typing import Callable, Sequence

import pygame

KeyStateProvider = Callable[[], Sequence[bool]]


class KeyboardDevice:
    """Snapshot of which keys are held this frame.

    Polling key *state* (rather than counting KEYDOWN/KEYUP events) makes
    simultaneous keys trivial: two players on one keyboard simply read
    different entries of the same snapshot, so neither can "consume" the
    other's key. pygame keeps this state current as long as the event
    queue is pumped every frame, which the game loop does.

    ``key_state_provider`` is injectable so tests can simulate keys.
    """

    def __init__(self, key_state_provider: KeyStateProvider = pygame.key.get_pressed) -> None:
        self._key_state_provider = key_state_provider
        self._key_state: Sequence[bool] = ()

    def poll(self) -> None:
        self._key_state = self._key_state_provider()

    def is_pressed(self, key_code: int) -> bool:
        try:
            return bool(self._key_state[key_code])
        except IndexError:
            # Before the first poll (or with a fake state) unknown keys are released.
            return False
