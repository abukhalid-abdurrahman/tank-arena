"""Large text in the middle of the screen: the round countdown and the pause label."""

from typing import Dict, Protocol, Tuple

import pygame

from resources.asset_catalog import FontId
from ui.colors import BLACK, WHITE
from ui.text_rendering import render_shadowed_text

FONT_SIZE = 64
SHADOW_OFFSET = (4, 4)


class FontSource(Protocol):
    def get_font(self, font_id: FontId, size: int) -> pygame.font.Font: ...


class CenterText:
    """The minimal presentation for the battle's countdown and pause: one centered line, no UI system.

    Each distinct text is rendered once, the first time it is shown, and
    then only blitted. A countdown shows at most a handful of different
    numbers, so the cache stays tiny, and no text image is created per frame.
    """

    def __init__(self, fonts: FontSource, screen_size: Tuple[int, int]) -> None:
        self._font = fonts.get_font(FontId.PRESS_START_2P, FONT_SIZE)
        self._center = (screen_size[0] // 2, screen_size[1] // 2)
        self._rendered: Dict[str, pygame.Surface] = {}

    def render(self, surface: pygame.Surface, text: str) -> None:
        image = self._rendered.get(text)
        if image is None:
            image = self._rendered[text] = render_shadowed_text(self._font, text, WHITE, BLACK, SHADOW_OFFSET)
        surface.blit(image, image.get_rect(center=self._center))
