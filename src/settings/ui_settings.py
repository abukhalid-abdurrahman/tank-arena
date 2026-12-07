"""User-interface layout, menu behaviour and UI sounds.

Kept apart from gameplay settings on purpose: making the HUD bigger or a
menu click louder must never be able to change how the game plays.

Units: pixels for sizes, seconds for time, 0..1 for volumes.
"""

from dataclasses import dataclass, field

from resources.asset_catalog import SoundId
from settings.schema import bounded

# Below this, the pixel font is no longer readable.
MIN_FONT_SIZE = 6
MIN_ICON_SIZE = 8
MIN_BAR_SIZE = 4


@dataclass(frozen=True)
class HudSettings:
    """The strip along the top of the screen: one panel per player, the match panel in the middle."""

    margin: int = bounded(4, minimum=0)  # gap between the panels and the screen edge
    padding: int = bounded(6, minimum=0)  # gap inside a panel, between its parts
    panel_height: int = bounded(36, minimum=MIN_ICON_SIZE)
    player_panel_width: int = bounded(400, minimum=MIN_BAR_SIZE)
    match_panel_width: int = bounded(200, minimum=MIN_BAR_SIZE)
    font_size: int = bounded(12, minimum=MIN_FONT_SIZE)
    small_font_size: int = bounded(8, minimum=MIN_FONT_SIZE)
    health_bar_width: int = bounded(150, minimum=MIN_BAR_SIZE)
    health_bar_height: int = bounded(16, minimum=MIN_BAR_SIZE)
    # At or below this share of maximum health the bar turns red.
    low_health_fraction: float = bounded(0.3, minimum=0.0, maximum=1.0)
    icon_size: int = bounded(24, minimum=MIN_ICON_SIZE)
    # How long "FIGHT!" stays on screen once a round's countdown is over.
    fight_message_duration: float = bounded(0.8, minimum=0.0)

    @property
    def strip_width(self) -> int:
        """Narrowest screen the top strip fits on: a margin, three panels and a ``padding`` gap between each."""
        return 2 * self.margin + 2 * self.player_panel_width + self.match_panel_width + 2 * self.padding


@dataclass(frozen=True)
class MenuSettings:
    """Main menu and pause menu: button look, navigation sounds and the settings page."""

    title_font_size: int = bounded(32, minimum=MIN_FONT_SIZE)
    button_font_size: int = bounded(16, minimum=MIN_FONT_SIZE)
    hint_font_size: int = bounded(10, minimum=MIN_FONT_SIZE)
    button_width: int = bounded(360, minimum=MIN_BAR_SIZE)
    button_height: int = bounded(44, minimum=MIN_BAR_SIZE)
    button_spacing: int = bounded(12, minimum=0)
    logo_size: int = bounded(140, minimum=MIN_ICON_SIZE)
    navigate_sound: SoundId = SoundId.MENU_NAVIGATION
    confirm_sound: SoundId = SoundId.BUTTON_SELECTION
    back_sound: SoundId = SoundId.MENU_NAVIGATION
    # How much one Left/Right press changes a volume on the settings page.
    volume_step: float = bounded(0.1, minimum=0.01, maximum=1.0)
    # After the last round, input is ignored this long before "continue"
    # is accepted, so a shot fired at the very end cannot skip the result.
    match_end_continue_delay: float = bounded(1.5, minimum=0.0)


@dataclass(frozen=True)
class UiSettings:
    hud: HudSettings = field(default_factory=HudSettings)
    menu: MenuSettings = field(default_factory=MenuSettings)
