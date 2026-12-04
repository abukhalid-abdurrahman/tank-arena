"""Text rendering helpers."""

from typing import Tuple

import pygame

from ui.colors import Color


def render_shadowed_text(
    font: pygame.font.Font,
    text: str,
    color: Color,
    shadow_color: Color,
    shadow_offset: Tuple[int, int],
) -> pygame.Surface:
    """Render ``text`` with a drop shadow so it stays readable over busy backgrounds."""
    foreground = font.render(text, True, color)
    shadow = font.render(text, True, shadow_color)
    offset_x, offset_y = shadow_offset
    combined = pygame.Surface(
        (foreground.get_width() + offset_x, foreground.get_height() + offset_y), pygame.SRCALPHA
    )
    combined.blit(shadow, shadow_offset)
    combined.blit(foreground, (0, 0))
    return combined
