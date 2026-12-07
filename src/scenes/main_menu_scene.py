"""Main menu scene (Scene ID 0): Start Game, Settings, Exit."""

from typing import Callable, Optional, Sequence, Tuple

import pygame

import strings
from audio.audio_mixer import AudioMixer
from input_system.actions import InputEvent
from input_system.input_system import InputSystem
from resources.asset_catalog import MusicId
from resources.resource_manager import ResourceManager
from scenes.scene import Scene
from scenes.scene_id import SceneId
from settings import MenuSettings
from ui.main_menu import MainMenu, MainMenuRequest
from ui.menu_input import MenuInputTranslator


class MainMenuScene(Scene):
    """Connects the ``MainMenu`` screen to player input, the scene flow and the application.

    * **Input**: every player can navigate. Before a match nobody owns the
      screen, and either player (keyboard or DualSense) should be able to
      start it. Events arrive in fixed player order, so two players
      pressing in the same frame always resolve the same way.
    * **Start Game** switches to a *new* Battle scene. The SceneManager
      builds every scene fresh from its factory, and the Battle scene's
      own setup (``MatchManager.start``: round 1, zero scores, the long
      match countdown) is the one and only way a match begins, so a new
      match can never inherit anything from the previous one.
    * **Exit** asks the application to quit through ``quit_game``; the game
      loop then shuts down cleanly, exactly as when the window is closed.
    """

    music = MusicId.BACKGROUND

    def __init__(
        self,
        resources: ResourceManager,
        screen_size: Tuple[int, int],
        settings: MenuSettings,
        input_system: InputSystem,
        player_ids: Sequence[int],
        audio: AudioMixer,
        quit_game: Callable[[], None],
    ) -> None:
        self._resources = resources
        self._screen_size = screen_size
        self._settings = settings
        self._input_system = input_system
        self._player_ids = tuple(player_ids)
        self._audio = audio
        self._quit_game = quit_game
        self._menu: Optional[MainMenu] = None
        self._menu_input = MenuInputTranslator()
        self._next_scene: Optional[SceneId] = None

    @property
    def menu(self) -> MainMenu:
        if self._menu is None:
            raise RuntimeError(strings.SCENE_NOT_ENTERED.format(part="main menu"))
        return self._menu

    def on_enter(self) -> None:
        # Images are already cached (warmed by the loading screen); only the
        # scaled copies are made here, once per visit.
        self._menu = MainMenu(self._resources, self._screen_size, self._settings, self._audio)
        for player_id in self._player_ids:
            self._input_system.player(player_id).subscribe(self._on_player_input)

    def on_exit(self) -> None:
        for player_id in self._player_ids:
            self._input_system.player(player_id).unsubscribe(self._on_player_input)
        # The scaled images belong to this visit; the originals stay cached.
        self._menu = None

    def update(self, delta_time: float) -> Optional[SceneId]:
        return self._next_scene

    def render(self, surface: pygame.Surface) -> None:
        self.menu.render(surface)

    def _on_player_input(self, event: InputEvent) -> None:
        command = self._menu_input.translate(event)
        if command is None or self._menu is None:
            return
        request = self._menu.handle(command)
        if request is MainMenuRequest.START_GAME and self._next_scene is None:
            self._next_scene = SceneId.BATTLE
        elif request is MainMenuRequest.EXIT:
            self._quit_game()
