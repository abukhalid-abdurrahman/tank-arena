"""Loading screen: prepares game resources while showing an animated background."""

import logging
from typing import Dict, Optional, Tuple

import pygame

import strings
from resources.asset_catalog import FontId, ImageId
from resources.asset_preloader import AssetPreloader
from resources.resource_manager import ResourceManager
from scenes.scene import Scene
from scenes.scene_id import SceneId
from settings import LoadingSettings
from ui.animated_dots_text import AnimatedDotsText
from ui.colors import BLACK, WHITE
from ui.image_scaling import stretch_to_size
from ui.text_rendering import render_shadowed_text

LOADING_FONT_SIZE = 28
LOADING_TEXT_BOTTOM_MARGIN = 48
LOADING_TEXT_SHADOW_OFFSET = (3, 3)

# Share of each frame spent loading; the rest stays free for drawing the
# frame, so the animation stays smooth while assets load.
LOADING_FRAME_BUDGET_SHARE = 0.5

logger = logging.getLogger(__name__)


class LoadingScene(Scene):
    """Runs the asset preloader and leaves once loading *and* the minimum duration are done.

    The scene does not know which scene comes next: the caller passes
    ``next_scene``, so changing the startup flow never touches this class.

    The two exit conditions do not depend on each other. Loading runs at
    full speed and finishes as early as it can. The minimum duration only
    keeps the finished screen visible a little longer and never slows the
    loading down.
    """

    def __init__(
        self,
        resources: ResourceManager,
        preloader: AssetPreloader,
        settings: LoadingSettings,
        screen_size: Tuple[int, int],
        target_fps: int,
        next_scene: SceneId,
    ) -> None:
        self._resources = resources
        self._preloader = preloader
        self._min_duration = settings.min_loading_duration
        self._screen_size = screen_size
        self._frame_budget = LOADING_FRAME_BUDGET_SHARE / target_fps
        self._next_scene = next_scene
        self._elapsed = 0.0
        self._loading_text = AnimatedDotsText(strings.LOADING_TEXT, settings.dots_step_interval)
        self._background: Optional[pygame.Surface] = None
        self._text_frames: Dict[str, pygame.Surface] = {}
        self._text_position = (0, 0)

    @property
    def is_finished(self) -> bool:
        return self._preloader.is_complete and self._elapsed >= self._min_duration

    def on_enter(self) -> None:
        # The loading screen's own background and font are fetched first,
        # through the same ResourceManager, before the preloader runs. When
        # the preloader later reaches LOADING_SCREEN it gets a cache hit,
        # so nothing is loaded twice.
        self._background = stretch_to_size(self._resources.get_image(ImageId.LOADING_SCREEN), self._screen_size)
        font = self._resources.get_font(FontId.PRESS_START_2P, LOADING_FONT_SIZE)

        # Pre-render every animation frame once instead of calling
        # font.render() each frame, which would allocate a new surface every time.
        self._text_frames = {
            text: render_shadowed_text(font, text, WHITE, BLACK, LOADING_TEXT_SHADOW_OFFSET)
            for text in self._loading_text.frames
        }
        self._text_position = self._bottom_center_position()

    def update(self, delta_time: float) -> Optional[SceneId]:
        # delta_time is the real time the last frame took (it includes the time
        # spent loading), so adding it up measures the actual time on screen
        # without any sleep().
        self._elapsed += delta_time
        self._loading_text.update(delta_time)

        if not self._preloader.is_complete:
            self._preloader.load_for(self._frame_budget)
            if self._preloader.is_complete:
                logger.info(
                    strings.LOG_PRELOAD_COMPLETE.format(count=self._preloader.total_count, seconds=self._elapsed)
                )

        return self._next_scene if self.is_finished else None

    def render(self, surface: pygame.Surface) -> None:
        surface.blit(self._background, (0, 0))
        surface.blit(self._text_frames[self._loading_text.text], self._text_position)

    def _bottom_center_position(self) -> Tuple[int, int]:
        # Center the *widest* frame and draw every frame from that same left
        # edge. Centering each frame separately would make "Loading" shift
        # sideways every time a dot is added.
        widest = max(self._text_frames.values(), key=lambda frame: frame.get_width())
        screen_width, screen_height = self._screen_size
        left = (screen_width - widest.get_width()) // 2
        top = screen_height - LOADING_TEXT_BOTTOM_MARGIN - widest.get_height()
        return left, top
