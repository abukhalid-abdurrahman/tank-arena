"""The pause menu: Resume, Restart, Main Menu, Exit, drawn over the frozen battle."""

from enum import Enum, auto
from typing import Callable, Optional, Protocol, Tuple

import pygame

import strings
from resources.asset_catalog import FontId, ImageId, SoundId
from settings import MenuSettings
from ui.colors import BLACK, DIM_ALPHA, UI_HIGHLIGHT, UI_TEXT_MUTED
from ui.menu import Menu, MenuCommand, MenuFeedback, MenuItem, menu_sound
from ui.menu_view import MenuView
from ui.text_cache import TextCache

# The metal frame in pause_menu.png (344x192), in image pixels: the panel the
# buttons sit in. Like the result banner's text positions, this describes the
# art asset, so it lives next to the code that draws it.
FRAME_IN_IMAGE = pygame.Rect(102, 34, 140, 115)
# The panel is enlarged by this whole-number factor, keeping the pixel art crisp.
FRAME_SCALE = 4
TITLE_TOP_IN_FRAME = 16  # image pixels from the frame's top to the title
CONTENT_BOTTOM_IN_FRAME = 106  # image pixels from the frame's top to the bottom of its dark panel
OWNER_GAP = 6  # screen pixels between the title and the "MENU: PLAYER n" line


class PauseChoice(Enum):
    RESUME = auto()
    RESTART = auto()
    MAIN_MENU = auto()
    EXIT = auto()


PAUSE_ITEMS = (
    MenuItem(PauseChoice.RESUME, strings.PAUSE_RESUME),
    MenuItem(PauseChoice.RESTART, strings.PAUSE_RESTART),
    MenuItem(PauseChoice.MAIN_MENU, strings.PAUSE_MAIN_MENU),
    MenuItem(PauseChoice.EXIT, strings.PAUSE_EXIT),
)


class PauseMenuResources(Protocol):
    def get_image(self, image_id: ImageId) -> pygame.Surface: ...

    def get_font(self, font_id: FontId, size: int) -> pygame.font.Font: ...


class PauseMenu:
    """Who controls the menu, which button is selected, and how it looks. It acts on nothing itself.

    **Ownership**: the menu belongs to the player who paused. Only that
    player's commands move the selection or choose, so a second player
    cannot resume or restart the game behind the first one's back, and two
    controllers can never fight over the selection. The owner's Pause
    button means Back, which is Resume.

    ``handle`` *returns* the choice; the battle's Paused state decides what
    Resume, Restart, Main Menu and Exit do. The menu only plays its clicks.
    """

    def __init__(
        self,
        resources: PauseMenuResources,
        screen_size: Tuple[int, int],
        settings: MenuSettings,
        play_sound: Callable[[SoundId], None],
    ) -> None:
        self._settings = settings
        self._play_sound = play_sound
        self._menu: Menu[PauseChoice] = Menu(PAUSE_ITEMS, back_item=PauseChoice.RESUME)
        self._view = MenuView(resources, settings)
        self._owner_id: Optional[int] = None
        # Prepared once: the dimming layer, the enlarged frame and the texts.
        self._dim = pygame.Surface(screen_size, pygame.SRCALPHA)
        self._dim.fill((*BLACK, DIM_ALPHA))
        art = resources.get_image(ImageId.PAUSE_MENU)
        frame = art.subsurface(FRAME_IN_IMAGE.clip(art.get_rect()))
        self._frame = pygame.transform.scale(
            frame, (frame.get_width() * FRAME_SCALE, frame.get_height() * FRAME_SCALE)
        )
        self._frame_rect = self._frame.get_rect(center=(screen_size[0] // 2, screen_size[1] // 2))
        self._title = TextCache(resources.get_font(FontId.PRESS_START_2P, settings.title_font_size))
        self._hint = TextCache(resources.get_font(FontId.PRESS_START_2P, settings.hint_font_size))

    @property
    def owner_id(self) -> Optional[int]:
        return self._owner_id

    @property
    def menu(self) -> Menu[PauseChoice]:
        return self._menu

    @property
    def is_open(self) -> bool:
        return self._owner_id is not None

    def open(self, owner_id: int) -> None:
        """Show the menu for ``owner_id``, with Resume selected."""
        self._owner_id = owner_id
        self._menu.reset()

    def close(self) -> None:
        self._owner_id = None

    def handle(self, player_id: int, command: MenuCommand) -> Optional[PauseChoice]:
        """React to one player's command; return the choice when one is made (Back is Resume)."""
        if player_id != self._owner_id:
            return None
        response = self._menu.handle(command)
        sound = menu_sound(response.feedback, self._settings)
        if sound is not None:
            self._play_sound(sound)
        if response.feedback in (MenuFeedback.CONFIRMED, MenuFeedback.CANCELLED):
            return response.item_id
        return None

    def render(self, surface: pygame.Surface) -> None:
        if not self.is_open:
            return
        surface.blit(self._dim, (0, 0))
        surface.blit(self._frame, self._frame_rect)
        title = self._title.get(strings.BATTLE_PAUSED, UI_HIGHLIGHT)
        title_rect = title.get_rect(midtop=(self._frame_rect.centerx, self._frame_rect.top + TITLE_TOP_IN_FRAME * FRAME_SCALE))
        surface.blit(title, title_rect)
        owner = self._hint.get(strings.PAUSE_OWNER.format(player_id=self._owner_id), UI_TEXT_MUTED)
        owner_rect = owner.get_rect(midtop=(title_rect.centerx, title_rect.bottom + OWNER_GAP))
        surface.blit(owner, owner_rect)
        content_bottom = self._frame_rect.top + CONTENT_BOTTOM_IN_FRAME * FRAME_SCALE
        buttons_center = (self._frame_rect.centerx, (owner_rect.bottom + content_bottom) // 2)
        self._view.render(surface, self._menu, buttons_center)
