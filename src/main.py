"""Tanks Arena entry point.

Startup order matters, and each step depends on the previous one:

1. Settings are loaded first: they are tiny (milliseconds to parse), and the
   window resolution comes from them. A broken config fails here, before
   any window opens.
2. pygame and the window are initialized; the window icon is set.
3. Heavy assets are loaded *incrementally inside the game loop*, one task per
   frame. ``convert_alpha()`` needs an existing display, and keeping the loop
   running means the loading screen (next step) can render while loading.
"""

import logging
import sys
import time

import pygame

import strings
from paths import ASSETS_DIR, SETTINGS_FILE
from resources.asset_catalog import WINDOW_ICON
from resources.asset_preloader import AssetPreloader, build_preload_tasks
from resources.errors import AssetLoadError
from resources.icon_loader import load_window_icon
from resources.resource_manager import ResourceManager
from settings import GameSettings, SettingsError, load_settings
from window import create_window

EXIT_FAILURE = 1

logger = logging.getLogger(__name__)


def run(settings: GameSettings) -> None:
    pygame.init()
    try:
        create_window(settings.display, load_window_icon(ASSETS_DIR / WINDOW_ICON))
        resources = ResourceManager(ASSETS_DIR)
        preloader = _create_preloader(resources)
        _run_game_loop(settings, preloader)
        resources.release_all()
    finally:
        # Always shut pygame down, even when loading fails, so the window
        # and audio device are released cleanly.
        pygame.quit()


def _create_preloader(resources: ResourceManager) -> AssetPreloader:
    # pygame.init() silently skips the mixer when no audio device exists;
    # the game should still start, just without sound effects.
    sounds_available = pygame.mixer.get_init() is not None
    if not sounds_available:
        logger.warning(strings.LOG_SOUNDS_DISABLED)
    return AssetPreloader(build_preload_tasks(resources, include_sounds=sounds_available))


def _run_game_loop(settings: GameSettings, preloader: AssetPreloader) -> None:
    clock = pygame.time.Clock()
    loading_started_at = time.perf_counter()
    running = True

    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

        # Temporary: once the state machine exists, this becomes the update
        # step of the loading state, which will also draw the progress.
        if not preloader.is_complete:
            _load_next_asset(preloader, loading_started_at)

        pygame.display.flip()
        clock.tick(settings.display.fps)


def _load_next_asset(preloader: AssetPreloader, loading_started_at: float) -> None:
    task = preloader.load_next()
    if task is not None:
        logger.debug(
            strings.LOG_ASSET_LOADED.format(
                label=task.label, index=preloader.completed_count, total=preloader.total_count
            )
        )
    if preloader.is_complete:
        logger.info(
            strings.LOG_PRELOAD_COMPLETE.format(
                count=preloader.total_count, seconds=time.perf_counter() - loading_started_at
            )
        )


def main() -> int:
    logging.basicConfig(level=logging.INFO)
    try:
        run(load_settings(SETTINGS_FILE))
    except (SettingsError, AssetLoadError) as error:
        logger.error(strings.LOG_STARTUP_FAILED.format(error=error))
        return EXIT_FAILURE
    return 0


if __name__ == "__main__":
    sys.exit(main())
