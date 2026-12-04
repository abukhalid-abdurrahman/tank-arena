"""Creation of the game window."""

import pygame

import strings
from settings import DisplaySettings


def create_window(display: DisplaySettings, icon: pygame.Surface) -> pygame.Surface:
    """Open the game window and return its drawing surface.

    The icon is set *before* ``set_mode``: on some platforms (notably
    Windows) the window picks up its icon at creation time and ignores
    later changes.
    """
    pygame.display.set_caption(strings.WINDOW_TITLE)
    pygame.display.set_icon(icon)
    return pygame.display.set_mode((display.width, display.height))
