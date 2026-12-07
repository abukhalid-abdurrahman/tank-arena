"""Tanks Arena entry point.

Startup order matters, and each step depends on the previous one:

1. Settings and the level are loaded first: they are tiny (milliseconds to
   parse), and the window resolution comes from them. A broken config or
   level file fails here, before any window opens.
2. pygame and the window are initialized; the window icon is set.
3. The input system and the audio mixer are built from settings. Key
   names are resolved now, which needs an initialized pygame. Without an
   audio device the mixer is created disabled and the game runs silently.
4. The scenes are assembled and the game loop starts in the loading scene,
   which loads assets in per-frame time slices. ``convert_alpha()`` needs an
   existing display, and keeping the loop running keeps the loading
   animation smooth.

``main.py`` builds the game; it holds no game logic. The loop only pumps
events, hands them to the ``InputSystem``, the mute hotkey and the
``SceneManager``, and forwards time and drawing to the ``SceneManager``. It
never looks at a key or button itself.

Quitting has one path, ``ApplicationLifetime``: closing the window and a
menu's Exit both request it, and the loop then shuts down in order (the
active scene's cleanup, assets released, pygame closed).
"""

import logging
import sys
from functools import partial
from typing import Protocol, Sequence, Tuple

import pygame

import strings
from application import ApplicationLifetime
from audio.audio_mixer import AudioMixer
from audio.mute_hotkey import MuteHotkey
from arena.level_definition import LevelDefinition, load_level, require_level_fits_window
from paths import ASSETS_DIR, LEVELS_DIR, SETTINGS_FILE
from resources.asset_catalog import WINDOW_ICON
from resources.asset_preloader import AssetPreloader, build_preload_tasks
from resources.errors import AssetLoadError
from input_system.input_factory import InputConfigurationError, build_input_system
from input_system.input_system import InputSystem
from resources.icon_loader import load_window_icon
from resources.resource_manager import ResourceManager
from scenes.battle_scene import BattleScene
from scenes.loading_scene import LoadingScene
from scenes.main_menu_scene import MainMenuScene
from scenes.scene_id import SceneId
from scenes.scene_manager import SceneManager
from settings import GameSettings, SettingsError, load_settings
from window import create_window

EXIT_SUCCESS = 0
EXIT_FAILURE = 1
MILLISECONDS_PER_SECOND = 1000.0

# Scene shown after loading. The loading scene itself does not know it.
STARTUP_SCENE = SceneId.MAIN_MENU

logger = logging.getLogger(__name__)


class EventHandler(Protocol):
    def handle_event(self, event: pygame.event.Event) -> None: ...


def run(settings: GameSettings, level: LevelDefinition) -> None:
    pygame.init()
    try:
        screen = create_window(settings.display, load_window_icon(ASSETS_DIR / WINDOW_ICON))
        resources = ResourceManager(ASSETS_DIR)
        input_system = build_input_system(settings.input)
        audio = AudioMixer(
            settings.audio, resources, resources.get_music_path, enabled=pygame.mixer.get_init() is not None
        )
        mute_hotkey = MuteHotkey(audio, _resolve_mute_key(settings.audio.mute_key))
        lifetime = ApplicationLifetime()
        scene_manager = _build_scene_manager(
            settings, level, resources, input_system, audio, screen.get_size(), lifetime
        )
        _run_game_loop(
            settings, (input_system, mute_hotkey, scene_manager), input_system, scene_manager, screen, lifetime
        )
        # Orderly shutdown: the active scene releases its objects, input
        # subscriptions and sound loops before the assets and pygame go.
        scene_manager.shutdown()
        resources.release_all()
    finally:
        # Always shut pygame down, even when loading fails, so the window
        # and audio device are released cleanly.
        pygame.quit()


def _build_scene_manager(
    settings: GameSettings,
    level: LevelDefinition,
    resources: ResourceManager,
    input_system: InputSystem,
    audio: AudioMixer,
    screen_size: Tuple[int, int],
    lifetime: ApplicationLifetime,
) -> SceneManager:
    """Register the scene factories (Scene ID and how to build that scene) and start with loading."""
    player_ids = [player.player_id for player in settings.battle.players]
    scene_factories = {
        SceneId.MAIN_MENU: partial(
            MainMenuScene,
            resources,
            screen_size,
            settings.ui.menu,
            input_system,
            player_ids,
            audio,
            lifetime.request_quit,
        ),
        SceneId.BATTLE: partial(
            BattleScene,
            resources,
            settings.battle,
            input_system,
            screen_size,
            audio,
            level,
            settings.ui,
            lifetime.request_quit,
        ),
    }
    loading_scene = LoadingScene(
        resources=resources,
        preloader=_create_preloader(resources),
        settings=settings.loading,
        screen_size=screen_size,
        target_fps=settings.display.fps,
        next_scene=STARTUP_SCENE,
    )
    # The manager applies each scene's declared music, so scenes never start tracks themselves.
    return SceneManager(scene_factories, initial_scene=loading_scene, music=audio)


def _resolve_mute_key(key_name: str) -> int:
    try:
        return pygame.key.key_code(key_name)
    except ValueError as error:
        raise InputConfigurationError(strings.AUDIO_UNKNOWN_MUTE_KEY.format(key_name=key_name)) from error


def _create_preloader(resources: ResourceManager) -> AssetPreloader:
    # pygame.init() silently skips the mixer when no audio device exists;
    # the game should still start, just without sound effects.
    sounds_available = pygame.mixer.get_init() is not None
    if not sounds_available:
        logger.warning(strings.LOG_SOUNDS_DISABLED)
    return AssetPreloader(build_preload_tasks(resources, include_sounds=sounds_available))


def _run_game_loop(
    settings: GameSettings,
    event_handlers: Sequence[EventHandler],
    input_system: InputSystem,
    scene_manager: SceneManager,
    screen: pygame.Surface,
    lifetime: ApplicationLifetime,
) -> None:
    clock = pygame.time.Clock()
    delta_time = 0.0

    while lifetime.is_running:
        # Draining the queue every frame keeps the OS seeing the window as
        # responsive, and keeps pygame's keyboard state current for polling.
        for event in pygame.event.get():
            # Closing the window is an application-level concern, handled
            # the same way in every scene.
            if event.type == pygame.QUIT:
                lifetime.request_quit()
            else:
                for handler in event_handlers:
                    handler.handle_event(event)

        # Input is resolved before the scene updates, so gameplay always
        # sees this frame's input.
        input_system.update()
        scene_manager.update(delta_time)
        scene_manager.render(screen)
        pygame.display.flip()

        # tick() caps the frame rate and returns the real time since the
        # previous frame; scenes use it so speed does not depend on FPS.
        delta_time = clock.tick(settings.display.fps) / MILLISECONDS_PER_SECOND


def main() -> int:
    logging.basicConfig(level=logging.INFO)
    try:
        settings = load_settings(SETTINGS_FILE)
        player_ids = [player.player_id for player in settings.battle.players]
        level_path = LEVELS_DIR / settings.battle.arena.level
        level = load_level(level_path, player_ids)
        require_level_fits_window(level, level_path, (settings.display.width, settings.display.height))
        run(settings, level)
    except (SettingsError, AssetLoadError, InputConfigurationError) as error:
        logger.error(strings.LOG_STARTUP_FAILED.format(error=error))
        return EXIT_FAILURE
    return EXIT_SUCCESS


if __name__ == "__main__":
    sys.exit(main())
