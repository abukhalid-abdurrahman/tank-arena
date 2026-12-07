"""The main menu screen: Start Game, Settings, Exit, and a small audio settings page."""

import math
from enum import Enum, auto
from typing import Callable, Dict, Mapping, Optional, Protocol, Tuple

import pygame

import strings
from resources.asset_catalog import FontId, ImageAsset, ImageId, SoundId
from settings import MenuSettings
from ui.colors import UI_TEXT, UI_TEXT_MUTED
from ui.image_scaling import stretch_to_size
from ui.menu import DECREASE, Menu, MenuCommand, MenuFeedback, MenuItem, menu_sound
from ui.menu_view import MenuView
from ui.text_cache import TextCache

PERCENT = 100
GRID_TOLERANCE = 1e-6  # 0.3 / 0.1 is 2.9999999999999996 in floating point, and must count as 3
VOLUME_DECIMALS = 6
LOGO_TOP = 16
TITLE_GAP = 10  # between the logo and the title
BUTTONS_GAP = 36  # between the title and the first button
HINT_BOTTOM_MARGIN = 20
TITLE_SHADOW = (4, 4)


class MainMenuItem(Enum):
    START_GAME = auto()
    SETTINGS = auto()
    EXIT = auto()
    MUSIC_VOLUME = auto()
    EFFECTS_VOLUME = auto()
    SOUND = auto()
    BACK = auto()


class MainMenuPage(Enum):
    MAIN = auto()
    SETTINGS = auto()


class MainMenuRequest(Enum):
    """What the menu asks its scene to do; the scene owns how."""

    START_GAME = auto()
    EXIT = auto()


# Only audio settings are offered: they are the only player-facing settings
# the game can change while running (volumes and mute already exist in the
# AudioMixer). Graphics or key remapping would need new systems first.
PAGES: Mapping[MainMenuPage, Tuple[MenuItem[MainMenuItem], ...]] = {
    MainMenuPage.MAIN: (
        MenuItem(MainMenuItem.START_GAME, strings.MENU_START_GAME),
        MenuItem(MainMenuItem.SETTINGS, strings.MENU_SETTINGS),
        MenuItem(MainMenuItem.EXIT, strings.MENU_EXIT),
    ),
    MainMenuPage.SETTINGS: (
        MenuItem(MainMenuItem.MUSIC_VOLUME, strings.MENU_MUSIC_VOLUME, adjustable=True),
        MenuItem(MainMenuItem.EFFECTS_VOLUME, strings.MENU_EFFECTS_VOLUME, adjustable=True),
        MenuItem(MainMenuItem.SOUND, strings.MENU_SOUND, adjustable=True),
        MenuItem(MainMenuItem.BACK, strings.MENU_BACK),
    ),
}
PAGE_TITLES: Mapping[MainMenuPage, str] = {
    MainMenuPage.MAIN: strings.MENU_TITLE,
    MainMenuPage.SETTINGS: strings.MENU_SETTINGS_TITLE,
}
PAGE_HINTS: Mapping[MainMenuPage, str] = {
    MainMenuPage.MAIN: strings.MENU_HINT,
    MainMenuPage.SETTINGS: strings.MENU_SETTINGS_HINT,
}
# Back from the settings page returns to the main page; the main page has no Back.
BACK_ITEMS: Mapping[MainMenuPage, Optional[MainMenuItem]] = {
    MainMenuPage.MAIN: None,
    MainMenuPage.SETTINGS: MainMenuItem.BACK,
}


class AudioControls(Protocol):
    """The part of the AudioMixer the menu uses: the settings it shows, and the clicks it plays."""

    @property
    def music_volume(self) -> float: ...

    @property
    def effects_volume(self) -> float: ...

    @property
    def is_muted(self) -> bool: ...

    def set_music_volume(self, volume: float) -> None: ...

    def set_effects_volume(self, volume: float) -> None: ...

    def set_muted(self, muted: bool) -> None: ...

    def play(self, sound_id: SoundId, volume: float = 1.0) -> None: ...


class MenuResources(Protocol):
    def get_image(self, image_id: ImageAsset) -> pygame.Surface: ...

    def get_font(self, font_id: FontId, size: int) -> pygame.font.Font: ...


def stepped_volume(volume: float, step: float, direction: int) -> float:
    """The next point of the ``step`` grid above (direction +1) or below (-1) ``volume``, within 0..1.

    Working in whole grid points stops floating-point drift (ten steps of
    0.1 from 0 land on exactly 1.0), and a configured volume between two
    points (0.35) moves to the nearest point in the chosen direction.
    """
    position = volume / step
    if direction > 0:
        target = math.floor(position + GRID_TOLERANCE) + 1
    else:
        target = math.ceil(position - GRID_TOLERANCE) - 1
    return min(1.0, max(0.0, round(target * step, VOLUME_DECIMALS)))


class MainMenu:
    """The menu's pages, selection and drawing. Start and Exit are *requests* for the scene.

    The settings page changes the AudioMixer directly through its public
    setters: those are presentation settings, not gameplay, and the mixer
    already applies them live. They last for the session; they are not
    written back to ``settings.json``.
    """

    def __init__(
        self,
        resources: MenuResources,
        screen_size: Tuple[int, int],
        settings: MenuSettings,
        audio: AudioControls,
    ) -> None:
        self._settings = settings
        self._audio = audio
        self._screen_size = screen_size
        self._menus: Dict[MainMenuPage, Menu[MainMenuItem]] = {
            page: Menu(items, back_item=BACK_ITEMS[page]) for page, items in PAGES.items()
        }
        self._page = MainMenuPage.MAIN
        self._view = MenuView(resources, settings)
        self._title = TextCache(resources.get_font(FontId.PRESS_START_2P, settings.title_font_size), TITLE_SHADOW)
        self._hint = TextCache(resources.get_font(FontId.PRESS_START_2P, settings.hint_font_size))
        # Scaled once per visit: the background (pixel art, enlarged crisply) and the logo.
        self._background = stretch_to_size(resources.get_image(ImageId.MAIN_MENU), screen_size)
        logo = resources.get_image(ImageId.LOGO)
        self._logo = pygame.transform.smoothscale(logo, (settings.logo_size, settings.logo_size))
        self._handlers: Mapping[MainMenuItem, Callable[[int], Optional[MainMenuRequest]]] = {
            MainMenuItem.START_GAME: lambda step: MainMenuRequest.START_GAME,
            MainMenuItem.EXIT: lambda step: MainMenuRequest.EXIT,
            MainMenuItem.SETTINGS: lambda step: self._show(MainMenuPage.SETTINGS),
            MainMenuItem.BACK: lambda step: self._show(MainMenuPage.MAIN),
            MainMenuItem.MUSIC_VOLUME: self._change_music_volume,
            MainMenuItem.EFFECTS_VOLUME: self._change_effects_volume,
            MainMenuItem.SOUND: self._toggle_sound,
        }
        # What the settings page shows next to each adjustable item, read live from the mixer.
        self._values: Mapping[MainMenuItem, Callable[[], str]] = {
            MainMenuItem.MUSIC_VOLUME: lambda: _percent(audio.music_volume),
            MainMenuItem.EFFECTS_VOLUME: lambda: _percent(audio.effects_volume),
            MainMenuItem.SOUND: lambda: strings.MENU_SOUND_OFF if audio.is_muted else strings.MENU_SOUND_ON,
        }

    @property
    def page(self) -> MainMenuPage:
        return self._page

    @property
    def menu(self) -> Menu[MainMenuItem]:
        return self._menus[self._page]

    def handle(self, command: MenuCommand) -> Optional[MainMenuRequest]:
        """Navigate, change a setting or switch pages; return a request when Start or Exit is chosen."""
        response = self.menu.handle(command)
        sound = menu_sound(response.feedback, self._settings)
        if sound is not None:
            self._audio.play(sound)
        if response.item_id is None or response.feedback is MenuFeedback.MOVED:
            return None
        return self._handlers[response.item_id](response.step)

    def render(self, surface: pygame.Surface) -> None:
        width, height = self._screen_size
        surface.blit(self._background, (0, 0))
        logo_rect = self._logo.get_rect(midtop=(width // 2, LOGO_TOP))
        surface.blit(self._logo, logo_rect)
        title = self._title.get(PAGE_TITLES[self._page], UI_TEXT)
        title_rect = title.get_rect(midtop=(width // 2, logo_rect.bottom + TITLE_GAP))
        surface.blit(title, title_rect)
        menu = self.menu
        settings = self._settings
        column_height = len(menu.items) * (settings.button_height + settings.button_spacing)
        center = (width // 2, title_rect.bottom + BUTTONS_GAP + column_height // 2)
        self._view.render(surface, menu, center, self._value_text)
        hint = self._hint.get(PAGE_HINTS[self._page], UI_TEXT_MUTED)
        surface.blit(hint, hint.get_rect(midbottom=(width // 2, height - HINT_BOTTOM_MARGIN)))

    # --- Item actions ---------------------------------------------------------------

    def _show(self, page: MainMenuPage) -> None:
        self._page = page
        self._menus[page].reset()

    def _change_music_volume(self, step: int) -> None:
        if step:
            self._audio.set_music_volume(stepped_volume(self._audio.music_volume, self._settings.volume_step, step))

    def _change_effects_volume(self, step: int) -> None:
        if step:
            self._audio.set_effects_volume(stepped_volume(self._audio.effects_volume, self._settings.volume_step, step))

    def _toggle_sound(self, step: int) -> None:
        # Confirm toggles; Left means off and Right means on, like a switch.
        muted = not self._audio.is_muted if step == 0 else step == DECREASE
        self._audio.set_muted(muted)

    def _value_text(self, item_id: MainMenuItem) -> Optional[str]:
        value = self._values.get(item_id)
        return value() if value is not None else None

def _percent(volume: float) -> str:
    return strings.MENU_PERCENT.format(percent=round(volume * PERCENT))
