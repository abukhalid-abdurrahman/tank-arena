"""Draws a ``Menu`` as a column of pixel-style buttons, the selected one highlighted."""

from typing import Callable, Optional, Protocol, Tuple

import pygame

import strings
from resources.asset_catalog import FontId
from settings import MenuSettings
from ui.colors import (
    BUTTON_FILL,
    BUTTON_SELECTED_FILL,
    UI_HIGHLIGHT,
    UI_PANEL_BORDER,
    UI_TEXT,
)
from ui.menu import ItemId, Menu
from ui.text_cache import TextCache

BUTTON_BORDER = 3
MARKER_INSET = 14  # distance of the ">" "<" selection markers from the button's edges

ValueText = Callable[[ItemId], Optional[str]]


class FontSource(Protocol):
    def get_font(self, font_id: FontId, size: int) -> pygame.font.Font: ...


def button_column(count: int, center: Tuple[int, int], settings: MenuSettings) -> Tuple[pygame.Rect, ...]:
    """Rectangles of ``count`` buttons stacked around ``center``: a pure function, tested without drawing."""
    step = settings.button_height + settings.button_spacing
    total_height = count * settings.button_height + (count - 1) * settings.button_spacing
    top = center[1] - total_height // 2
    rects = []
    for index in range(count):
        rect = pygame.Rect(0, 0, settings.button_width, settings.button_height)
        rect.midtop = (center[0], top + index * step)
        rects.append(rect)
    return tuple(rects)


class MenuView:
    """Presentation of any ``Menu``: it reads the selection, it never changes it.

    One view serves every menu of a screen. Labels are rendered once
    through a ``TextCache``; a frame only fills a few rectangles and blits.
    The selected button stands out three ways (fill, yellow border and
    text, and arrow markers), so it is obvious even on a busy background.
    """

    def __init__(self, fonts: FontSource, settings: MenuSettings) -> None:
        self._settings = settings
        self._texts = TextCache(fonts.get_font(FontId.PRESS_START_2P, settings.button_font_size))

    def render(
        self,
        surface: pygame.Surface,
        menu: Menu[ItemId],
        center: Tuple[int, int],
        value_text: Optional[ValueText] = None,
    ) -> None:
        rects = button_column(len(menu.items), center, self._settings)
        for index, (item, rect) in enumerate(zip(menu.items, rects)):
            value = value_text(item.item_id) if value_text is not None else None
            label = item.label if value is None else strings.MENU_VALUE_ITEM.format(label=item.label, value=value)
            self._draw_button(surface, rect, label, selected=index == menu.selected_index)

    def _draw_button(self, surface: pygame.Surface, rect: pygame.Rect, label: str, selected: bool) -> None:
        surface.fill(UI_HIGHLIGHT if selected else UI_PANEL_BORDER, rect)
        surface.fill(BUTTON_SELECTED_FILL if selected else BUTTON_FILL, rect.inflate(-2 * BUTTON_BORDER, -2 * BUTTON_BORDER))
        color = UI_HIGHLIGHT if selected else UI_TEXT
        text = self._texts.get(label, color)
        surface.blit(text, text.get_rect(center=rect.center))
        if selected:
            left = self._texts.get(strings.MENU_MARKER_LEFT, color)
            right = self._texts.get(strings.MENU_MARKER_RIGHT, color)
            surface.blit(left, left.get_rect(midleft=(rect.left + MARKER_INSET, rect.centery)))
            surface.blit(right, right.get_rect(midright=(rect.right - MARKER_INSET, rect.centery)))
