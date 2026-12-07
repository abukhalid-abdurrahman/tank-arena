"""The "PLAYER 1 WINS" / "DRAW" panel shown when a round is over."""

import math
from typing import Dict, Optional, Protocol, Tuple

import pygame

import strings
from resources.asset_catalog import FontId, ImageId
from rounds.round_referee import RoundOutcome
from ui.colors import BLACK, WHITE
from ui.text_rendering import render_shadowed_text

# Where the text goes, in pixels of the original round_result.png (344x192):
# the large dark panel in the middle and the narrow slot below it. Like the
# animation atlas, this describes the art asset, so it lives next to the code
# that draws it rather than in gameplay configuration.
TITLE_CENTER_IN_IMAGE = (172, 91)
FOOTER_CENTER_IN_IMAGE = (172, 172)

# The banner is enlarged by a whole-number factor (crisp pixel art) chosen
# so it covers at most this share of the screen in each direction.
MAX_SCREEN_SHARE = 0.6
MIN_SCALE = 1

# Font sizes per unit of banner scale, so the text keeps fitting its panel.
TITLE_FONT_SIZE_PER_SCALE = 10
FOOTER_FONT_SIZE_PER_SCALE = 6
SHADOW_OFFSET_PER_SCALE = 1

# The battlefield stays visible but darkened behind the result.
DIM_ALPHA = 140


class BannerResources(Protocol):
    def get_image(self, image_id: ImageId) -> pygame.Surface: ...

    def get_font(self, font_id: FontId, size: int) -> pygame.font.Font: ...


def banner_scale(image_size: Tuple[int, int], screen_size: Tuple[int, int]) -> int:
    """The largest whole-number enlargement that keeps the banner within ``MAX_SCREEN_SHARE`` of the screen."""
    fits = [int(screen * MAX_SCREEN_SHARE // image) for image, screen in zip(image_size, screen_size)]
    return max(MIN_SCALE, min(fits))


class RoundResultBanner:
    """Draws the round's outcome and a countdown to the next round over the battlefield.

    Everything that can be prepared is prepared once: the scaled panel,
    the dimming layer and one text image per countdown second. The title
    is rendered once, in ``show``. ``render`` only blits, because creating
    text images every frame allocates new surfaces 60 times per second.

    The banner only presents an outcome; it never decides one.
    """

    def __init__(self, resources: BannerResources, screen_size: Tuple[int, int], countdown_seconds: float) -> None:
        image = resources.get_image(ImageId.ROUND_RESULT)
        self._scale = banner_scale(image.get_size(), screen_size)
        self._panel = pygame.transform.scale(
            image, (image.get_width() * self._scale, image.get_height() * self._scale)
        )
        self._panel_rect = self._panel.get_rect(center=(screen_size[0] // 2, screen_size[1] // 2))
        self._dim = pygame.Surface(screen_size, pygame.SRCALPHA)
        self._dim.fill((*BLACK, DIM_ALPHA))
        self._title_font = resources.get_font(FontId.PRESS_START_2P, TITLE_FONT_SIZE_PER_SCALE * self._scale)
        footer_font = resources.get_font(FontId.PRESS_START_2P, FOOTER_FONT_SIZE_PER_SCALE * self._scale)
        self._countdown: Dict[int, pygame.Surface] = {
            seconds: self._text(footer_font, strings.ROUND_NEXT_IN.format(seconds=seconds))
            for seconds in range(1, math.ceil(countdown_seconds) + 1)
        }
        self._title: Optional[pygame.Surface] = None

    @property
    def panel_rect(self) -> pygame.Rect:
        return self._panel_rect

    def show(self, outcome: RoundOutcome) -> None:
        text = strings.ROUND_DRAW if outcome.is_draw else strings.ROUND_PLAYER_WINS.format(player_id=outcome.winner)
        self._title = self._text(self._title_font, text)

    def render(self, surface: pygame.Surface, seconds_left: Optional[float]) -> None:
        """Draw the result; the "next round in" line only when a next round is coming (``seconds_left``)."""
        if self._title is None:
            return
        surface.blit(self._dim, (0, 0))
        surface.blit(self._panel, self._panel_rect)
        surface.blit(self._title, self._title.get_rect(center=self._on_panel(TITLE_CENTER_IN_IMAGE)))
        if seconds_left is None:
            return
        countdown = self._countdown.get(math.ceil(seconds_left))
        if countdown is not None:
            surface.blit(countdown, countdown.get_rect(center=self._on_panel(FOOTER_CENTER_IN_IMAGE)))

    def _on_panel(self, point_in_image: Tuple[int, int]) -> Tuple[int, int]:
        x, y = point_in_image
        return self._panel_rect.left + x * self._scale, self._panel_rect.top + y * self._scale

    def _text(self, font: pygame.font.Font, text: str) -> pygame.Surface:
        offset = SHADOW_OFFSET_PER_SCALE * self._scale
        return render_shadowed_text(font, text, WHITE, BLACK, (offset, offset))
