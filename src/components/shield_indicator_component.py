"""Shows that a shield status effect protects the object."""

import math

import pygame

from components.component import Component
from components.status_effects_component import StatusEffectsComponent
from status.status_effect import StatusEffectId

# In its last seconds the shield blinks, so players see it is about to drop.
WARNING_DURATION = 1.0
BLINKS_PER_SECOND = 5.0


def shield_is_visible(remaining: float) -> bool:
    """Steady while plenty of time is left, then on/off at ``BLINKS_PER_SECOND``."""
    if remaining <= 0:
        return False
    if remaining > WARNING_DURATION:
        return True
    return math.floor(remaining * BLINKS_PER_SECOND * 2) % 2 == 0


class ShieldIndicatorComponent(Component):
    """Draws a bubble around its owner while the SHIELD effect is active.

    Presentation only: it reads the status effects and never changes them.
    The ring image is prepared once and shared by every tank.
    """

    def __init__(self, status: StatusEffectsComponent, ring: pygame.Surface) -> None:
        super().__init__()
        self._status = status
        self._ring = ring

    def render(self, surface: pygame.Surface) -> None:
        if not shield_is_visible(self._status.remaining(StatusEffectId.SHIELD)):
            return
        position = self.game_object.transform.position
        surface.blit(self._ring, self._ring.get_rect(center=(round(position.x), round(position.y))))
