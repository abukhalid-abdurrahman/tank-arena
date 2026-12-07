"""The heads-up display: both players' health, ammunition and bonuses, the round and the score.

Layout, a strip along the top of the screen (over the arena's outer wall,
so it never hides the playing field)::

    [P1 ▮▮▮▮▮▯ 75/100  ⁍ 30  ⚡4 ◯2]   [ ROUND 2/5 ]   [P2 ▮▮▮▮▮▮ 100/100  ⁍ 28]
                                       [   1 : 0   ]

Two layers, like the rest of the UI:

* **view models** (``player_view``, ``match_texts``): pure functions that
  turn read-only game values into exactly what is shown ("75/100", "EMPTY",
  "4" seconds). Every HUD rule is tested here without pygame drawing.
* **``Hud``**: draws those views. Panels, icons and fonts are prepared
  once; a frame blits cached images and fills a few rectangles.

The HUD reads; it never writes. It gets ``PlayerStatus`` snapshots and a
``MatchInfo`` every frame and has no reference to a tank, the match or a
round, so it cannot change health, scores or anything else by accident.
"""

import math
from dataclasses import dataclass
from enum import Flag, auto
from typing import Mapping, Protocol, Sequence, Tuple

import pygame

import strings
from battle.player_status import PlayerStatus
from resources.asset_catalog import FontId, ImageAsset, SpriteId
from settings import HudSettings
from status.status_effect import StatusEffectId
from ui.colors import (
    HEALTH_BAR_BACKGROUND,
    HEALTH_BAR_FILL,
    HEALTH_BAR_LOW_FILL,
    PLAYER_COLORS,
    UI_PANEL_ALPHA,
    UI_PANEL_BORDER,
    UI_PANEL_FILL,
    UI_TEXT,
    UI_TEXT_MUTED,
    UI_WARNING,
    Color,
)
from ui.text_cache import TextCache

PANEL_BORDER = 2
BAR_BORDER = 1
EFFECT_TIMER_HEIGHT = 2  # the thin bar under a bonus icon that shrinks as it runs out
SMALL_SHADOW = (1, 1)
TEXT_INSET = 3  # distance of the match panel's two lines from its top and bottom edge
ICON_TEXT_GAP = 2  # between a bonus icon and its seconds

# Which picture stands for which timed effect: the bonus the player picked up.
EFFECT_ICONS: Mapping[StatusEffectId, SpriteId] = {
    StatusEffectId.SPEED_BOOST: SpriteId.SPEED_BOOST_BONUS,
    StatusEffectId.SHIELD: SpriteId.DEFENSIVE_SHIELD_BONUS,
}
AMMUNITION_ICON = SpriteId.SHELL


class HudSection(Flag):
    """Parts of the HUD a game state can show. Each state declares a combination."""

    NONE = 0
    MATCH = auto()  # round number and score
    HEALTH = auto()  # health bars (and who is destroyed)
    LOADOUT = auto()  # ammunition and active bonuses
    ALL = MATCH | HEALTH | LOADOUT


@dataclass(frozen=True)
class MatchInfo:
    """The match as the HUD sees it: plain numbers, scores in player order."""

    round_number: int
    total_rounds: int
    scores: Tuple[int, ...]


# --- View models: what is shown, decided without drawing ----------------------------------------


@dataclass(frozen=True)
class EffectView:
    effect_id: StatusEffectId
    seconds_text: str
    fraction_left: float


@dataclass(frozen=True)
class PlayerView:
    label: str
    health_text: str
    health_fraction: float
    health_is_low: bool
    is_destroyed: bool
    ammunition_text: str
    ammunition_is_empty: bool
    effects: Tuple[EffectView, ...]


def player_view(status: PlayerStatus, low_health_fraction: float) -> PlayerView:
    """Exactly what a player's panel shows for ``status``."""
    label = strings.HUD_PLAYER.format(player_id=status.player_id)
    if status.is_destroyed:
        return PlayerView(label, strings.HUD_DESTROYED, 0.0, True, True, "", False, ())
    # Rounded up: a tank with 0.4 health left is alive and must not read "0".
    health_text = strings.HUD_HEALTH.format(current=math.ceil(status.health), maximum=math.ceil(status.max_health))
    is_empty = status.ammunition == 0
    ammunition_text = strings.HUD_AMMUNITION_EMPTY if is_empty else strings.HUD_AMMUNITION.format(count=status.ammunition)
    effects = tuple(
        EffectView(
            timer.effect_id,
            strings.HUD_EFFECT_SECONDS.format(seconds=math.ceil(timer.remaining)),
            timer.fraction_left,
        )
        for timer in status.effects
    )
    fraction = status.health_fraction
    return PlayerView(
        label, health_text, fraction, fraction <= low_health_fraction, False, ammunition_text, is_empty, effects
    )


def match_texts(info: MatchInfo) -> Tuple[str, Tuple[str, ...]]:
    """The round line ("ROUND 2/5") and each player's score as text."""
    return (
        strings.HUD_ROUND.format(number=info.round_number, total=info.total_rounds),
        tuple(str(points) for points in info.scores),
    )


# --- Layout -------------------------------------------------------------------------------------


@dataclass(frozen=True)
class HudLayout:
    player_panels: Tuple[pygame.Rect, ...]  # left panel for the first player, right for the second
    match_panel: pygame.Rect


def hud_layout(screen_width: int, settings: HudSettings) -> HudLayout:
    """Panel rectangles in screen space; a pure function of the screen width and settings."""
    margin, height = settings.margin, settings.panel_height
    left = pygame.Rect(margin, margin, settings.player_panel_width, height)
    right = pygame.Rect(0, margin, settings.player_panel_width, height)
    right.right = screen_width - margin
    middle = pygame.Rect(0, margin, settings.match_panel_width, height)
    middle.centerx = screen_width // 2
    return HudLayout((left, right), middle)


# --- Drawing ------------------------------------------------------------------------------------


class HudResources(Protocol):
    def get_image(self, image_id: ImageAsset) -> pygame.Surface: ...

    def get_font(self, font_id: FontId, size: int) -> pygame.font.Font: ...


class Hud:
    """Draws the HUD sections a game state asks for, over the world and in screen space."""

    def __init__(self, resources: HudResources, screen_size: Tuple[int, int], settings: HudSettings) -> None:
        self._settings = settings
        self._layout = hud_layout(screen_size[0], settings)
        self._texts = TextCache(resources.get_font(FontId.PRESS_START_2P, settings.font_size))
        self._small_texts = TextCache(resources.get_font(FontId.PRESS_START_2P, settings.small_font_size), SMALL_SHADOW)
        self._panels = tuple(
            _panel(rect.size, PLAYER_COLORS[index % len(PLAYER_COLORS)])
            for index, rect in enumerate(self._layout.player_panels)
        )
        self._match_panel = _panel(self._layout.match_panel.size, UI_PANEL_BORDER)
        icon_size = settings.icon_size
        self._ammunition_icon = _icon(resources.get_image(AMMUNITION_ICON), icon_size)
        self._effect_icons = {
            effect_id: _icon(resources.get_image(sprite), icon_size) for effect_id, sprite in EFFECT_ICONS.items()
        }

    @property
    def layout(self) -> HudLayout:
        return self._layout

    @property
    def rendered_text_count(self) -> int:
        """How many text images are cached; lets a test prove that frames reuse them."""
        return self._texts.size + self._small_texts.size

    def render(
        self,
        surface: pygame.Surface,
        match: MatchInfo,
        players: Sequence[PlayerStatus],
        sections: HudSection,
    ) -> None:
        if HudSection.MATCH in sections:
            self._render_match(surface, match)
        if sections & (HudSection.HEALTH | HudSection.LOADOUT):
            for index, status in enumerate(players[: len(self._panels)]):
                view = player_view(status, self._settings.low_health_fraction)
                self._render_player(surface, index, view, sections)

    def _render_match(self, surface: pygame.Surface, match: MatchInfo) -> None:
        rect = self._layout.match_panel
        surface.blit(self._match_panel, rect)
        round_text, scores = match_texts(match)
        round_image = self._small_texts.get(round_text, UI_TEXT_MUTED)
        surface.blit(round_image, round_image.get_rect(midtop=(rect.centerx, rect.top + PANEL_BORDER + TEXT_INSET)))
        # "1 : 0", each score in its player's color.
        parts = [self._texts.get(points, PLAYER_COLORS[index % len(PLAYER_COLORS)]) for index, points in enumerate(scores)]
        separator = self._texts.get(strings.MATCH_SCORE_SEPARATOR, UI_TEXT)
        images = [image for pair in zip(parts, [separator] * len(parts)) for image in pair][:-1]
        x = rect.centerx - sum(image.get_width() for image in images) // 2
        bottom = rect.bottom - PANEL_BORDER - TEXT_INSET
        for image in images:
            surface.blit(image, image.get_rect(bottomleft=(x, bottom)))
            x += image.get_width()

    def _render_player(self, surface: pygame.Surface, index: int, view: PlayerView, sections: HudSection) -> None:
        settings = self._settings
        rect = self._layout.player_panels[index]
        surface.blit(self._panels[index], rect)
        x, center_y = rect.left + settings.padding + PANEL_BORDER, rect.centery
        label = self._texts.get(view.label, PLAYER_COLORS[index % len(PLAYER_COLORS)])
        surface.blit(label, label.get_rect(midleft=(x, center_y)))
        x += label.get_width() + settings.padding
        if HudSection.HEALTH in sections:
            x = self._render_health(surface, view, x, center_y) + settings.padding
        if HudSection.LOADOUT in sections and not view.is_destroyed:
            x = self._render_ammunition(surface, view, x, center_y) + settings.padding
            for effect in view.effects:
                x = self._render_effect(surface, effect, x, center_y) + settings.padding

    def _render_health(self, surface: pygame.Surface, view: PlayerView, x: int, center_y: int) -> int:
        settings = self._settings
        frame = pygame.Rect(0, 0, settings.health_bar_width, settings.health_bar_height)
        frame.midleft = (x, center_y)
        surface.fill(UI_PANEL_BORDER, frame)
        inner = frame.inflate(-2 * BAR_BORDER, -2 * BAR_BORDER)
        surface.fill(HEALTH_BAR_BACKGROUND, inner)
        fill_width = round(inner.width * min(1.0, max(0.0, view.health_fraction)))
        if fill_width > 0:
            color = HEALTH_BAR_LOW_FILL if view.health_is_low else HEALTH_BAR_FILL
            surface.fill(color, pygame.Rect(inner.left, inner.top, fill_width, inner.height))
        text = self._small_texts.get(view.health_text, UI_WARNING if view.is_destroyed else UI_TEXT)
        surface.blit(text, text.get_rect(center=frame.center))
        return frame.right

    def _render_ammunition(self, surface: pygame.Surface, view: PlayerView, x: int, center_y: int) -> int:
        icon = self._ammunition_icon
        surface.blit(icon, icon.get_rect(midleft=(x, center_y)))
        x += icon.get_width()
        text = self._texts.get(view.ammunition_text, UI_WARNING if view.ammunition_is_empty else UI_TEXT)
        surface.blit(text, text.get_rect(midleft=(x, center_y)))
        return x + text.get_width()

    def _render_effect(self, surface: pygame.Surface, effect: EffectView, x: int, center_y: int) -> int:
        icon = self._effect_icons[effect.effect_id]
        icon_rect = icon.get_rect(midleft=(x, center_y - EFFECT_TIMER_HEIGHT))
        surface.blit(icon, icon_rect)
        timer = pygame.Rect(icon_rect.left, icon_rect.bottom, round(icon_rect.width * effect.fraction_left), EFFECT_TIMER_HEIGHT)
        if timer.width > 0:
            surface.fill(UI_TEXT, timer)
        seconds = self._small_texts.get(effect.seconds_text, UI_TEXT)
        surface.blit(seconds, seconds.get_rect(midleft=(icon_rect.right + ICON_TEXT_GAP, center_y)))
        return icon_rect.right + ICON_TEXT_GAP + seconds.get_width()


def _panel(size: Tuple[int, int], border: Color) -> pygame.Surface:
    """A translucent dark plate with a colored outline, prepared once."""
    panel = pygame.Surface(size, pygame.SRCALPHA)
    panel.fill((*border, UI_PANEL_ALPHA))
    panel.fill((*UI_PANEL_FILL, UI_PANEL_ALPHA), panel.get_rect().inflate(-2 * PANEL_BORDER, -2 * PANEL_BORDER))
    return panel


def _icon(image: pygame.Surface, size: int) -> pygame.Surface:
    """``image`` scaled to fit a ``size`` square, keeping its proportions (shrinking: smoothscale)."""
    scale = size / max(image.get_size())
    target = (max(1, round(image.get_width() * scale)), max(1, round(image.get_height() * scale)))
    return pygame.transform.smoothscale(image, target)
