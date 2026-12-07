"""Rendered text, created once per distinct string and reused every frame."""

from typing import Dict, Tuple

import pygame

from ui.colors import BLACK, Color
from ui.text_rendering import render_shadowed_text

# HUD numbers change during a match (health 100, 75, 50...), so the cache
# grows a little. Past this many strings it is simply emptied: cheaper and
# simpler than tracking which entries are old, and it never happens in a
# normal match.
MAX_CACHED_TEXTS = 256
DEFAULT_SHADOW_OFFSET = (2, 2)


class TextCache:
    """Turns ``(text, color)`` into a shadowed text image, rendering each combination only once.

    Rendering text allocates a new surface; doing it for every label 60
    times per second is a classic pygame performance trap. With the cache,
    a label that does not change costs one dictionary lookup per frame.
    """

    def __init__(self, font: pygame.font.Font, shadow_offset: Tuple[int, int] = DEFAULT_SHADOW_OFFSET) -> None:
        self._font = font
        self._shadow_offset = shadow_offset
        self._rendered: Dict[Tuple[str, Color], pygame.Surface] = {}

    @property
    def size(self) -> int:
        return len(self._rendered)

    @property
    def line_height(self) -> int:
        return self._font.get_linesize()

    def get(self, text: str, color: Color) -> pygame.Surface:
        key = (text, color)
        image = self._rendered.get(key)
        if image is None:
            if len(self._rendered) >= MAX_CACHED_TEXTS:
                self._rendered.clear()
            image = self._rendered[key] = render_shadowed_text(self._font, text, color, BLACK, self._shadow_offset)
        return image

    def clear(self) -> None:
        self._rendered.clear()
