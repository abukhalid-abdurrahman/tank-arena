"""Draws an object's health as a bar above it."""

from dataclasses import dataclass

import pygame
from pygame.math import Vector2

from components.component import Component
from components.health_component import HealthComponent
from settings import HealthBarSettings
from ui.colors import HEALTH_BAR_BACKGROUND, HEALTH_BAR_BORDER, HEALTH_BAR_FILL, HEALTH_BAR_LOW_FILL, Color


@dataclass(frozen=True)
class HealthBarLayout:
    """Where the bar goes and how much of it is filled, for one health value."""

    frame: pygame.Rect  # the whole bar, border included
    fill: pygame.Rect  # the part that shows remaining health
    fill_color: Color


def health_bar_layout(center: Vector2, fraction: float, settings: HealthBarSettings) -> HealthBarLayout:
    """Lay out a bar centered ``settings.offset`` pixels above ``center``.

    A pure function of position, health share and settings, so the geometry
    is tested without drawing anything. The offset points straight up the
    screen, never along the object's facing, so the bar stays upright and
    above the tank whichever way the tank turns.
    """
    fraction = min(1.0, max(0.0, fraction))
    frame = pygame.Rect(0, 0, round(settings.width), round(settings.height))
    frame.center = (round(center.x), round(center.y - settings.offset))
    inner = frame.inflate(-2 * settings.border, -2 * settings.border)
    fill = pygame.Rect(inner.left, inner.top, round(inner.width * fraction), inner.height)
    is_low = fraction <= settings.low_health_fraction
    return HealthBarLayout(frame, fill, HEALTH_BAR_LOW_FILL if is_low else HEALTH_BAR_FILL)


class HealthBarComponent(Component):
    """Presentation of a sibling ``HealthComponent``: draws it, never changes it.

    The bar reads the current health every time it is drawn instead of
    subscribing to health changes. Drawing happens every frame anyway, and
    reading two numbers is cheaper and simpler than keeping a copy in sync.
    Health stays free of any pygame drawing code, and an object without
    this component (a crate, a training dummy) simply has no bar.

    The bar disappears with its owner: a destroyed object is no longer
    rendered and is removed from the scene.
    """

    def __init__(self, health: HealthComponent, settings: HealthBarSettings) -> None:
        super().__init__()
        self._health = health
        self._settings = settings

    @property
    def layout(self) -> HealthBarLayout:
        return health_bar_layout(self.game_object.transform.position, self._health.fraction, self._settings)

    def render_overlay(self, surface: pygame.Surface) -> None:
        # Overlay, not render: a wall in front of the tank may hide the hull,
        # but the player must still see how much health is left.
        layout = self.layout
        border = self._settings.border
        surface.fill(HEALTH_BAR_BORDER, layout.frame)
        surface.fill(HEALTH_BAR_BACKGROUND, layout.frame.inflate(-2 * border, -2 * border))
        if layout.fill.width > 0:
            surface.fill(layout.fill_color, layout.fill)
