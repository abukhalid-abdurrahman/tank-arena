"""Large text in the middle of the screen: the round countdown and "FIGHT!"."""

from typing import Protocol, Tuple

import pygame

from resources.asset_catalog import FontId
from ui.colors import WHITE
from ui.text_cache import TextCache

FONT_SIZE = 64
SHADOW_OFFSET = (4, 4)


class FontSource(Protocol):
    def get_font(self, font_id: FontId, size: int) -> pygame.font.Font: ...


class CenterText:
    """One big centered line over the battle: the countdown numbers and the start signal.

    Each distinct text is rendered once, the first time it is shown, and
    then only blitted. A countdown shows at most a handful of different
    numbers, so the cache stays tiny, and no text image is created per frame.
    """

    def __init__(self, fonts: FontSource, screen_size: Tuple[int, int]) -> None:
        self._texts = TextCache(fonts.get_font(FontId.PRESS_START_2P, FONT_SIZE), SHADOW_OFFSET)
        self._center = (screen_size[0] // 2, screen_size[1] // 2)

    def render(self, surface: pygame.Surface, text: str) -> None:
        image = self._texts.get(text, WHITE)
        surface.blit(image, image.get_rect(center=self._center))
