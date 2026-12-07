"""Central owner of the active scene and of scene transitions."""

from typing import Callable, Dict, Mapping, Optional, Protocol

import pygame

import strings
from resources.asset_catalog import MusicId
from scenes.scene import Scene
from scenes.scene_id import SceneId

SceneFactory = Callable[[], Scene]


class MusicPlayer(Protocol):
    """Plays one music track at a time; ``AudioMixer`` satisfies this."""

    def play_music(self, music_id: Optional[MusicId]) -> None: ...


class SceneNotRegisteredError(LookupError):
    """Raised when switching to a scene id that has no registered factory."""


class SceneManager:
    """Runs the active scene and performs every scene switch in one place.

    Scenes are registered as *factories*, not instances: each switch builds
    a fresh scene, so entering Battle again always starts from a clean state
    and an inactive scene holds no memory. The manager only knows ids and
    factories; what a scene needs (resources, settings) is bound into its
    factory when the game is assembled in ``main.py``.
    """

    def __init__(
        self,
        scene_factories: Mapping[SceneId, SceneFactory],
        initial_scene: Scene,
        music: Optional[MusicPlayer] = None,
    ) -> None:
        self._scene_factories: Dict[SceneId, SceneFactory] = dict(scene_factories)
        self._music = music
        self._current_scene = initial_scene
        self._is_shut_down = False
        self._enter_current_scene()

    @property
    def current_scene(self) -> Scene:
        return self._current_scene

    def switch_to(self, scene_id: SceneId) -> None:
        """Exit the active scene and enter a newly created scene ``scene_id``."""
        factory = self._scene_factories.get(scene_id)
        # Check before exiting the current scene, so a bad id never leaves
        # the game without an active scene.
        if factory is None:
            raise SceneNotRegisteredError(strings.SCENE_NOT_REGISTERED.format(scene_id=scene_id))

        self._current_scene.on_exit()
        self._current_scene = factory()
        self._enter_current_scene()

    def _enter_current_scene(self) -> None:
        # Music follows the scene's declaration; a scene switch is the only
        # moment it can change, so it is applied here and nowhere else.
        if self._music is not None:
            self._music.play_music(self._current_scene.music)
        self._current_scene.on_enter()

    def shutdown(self) -> None:
        """Exit the active scene for good, when the application quits.

        The scene's ``on_exit`` is where it releases what it holds (input
        subscriptions, game objects and their sound loops), so quitting
        runs the same cleanup as switching scenes. Calling it twice does
        nothing the second time.
        """
        if not self._is_shut_down:
            self._is_shut_down = True
            self._current_scene.on_exit()

    def handle_event(self, event: pygame.event.Event) -> None:
        self._current_scene.handle_event(event)

    def update(self, delta_time: float) -> None:
        next_scene_id: Optional[SceneId] = self._current_scene.update(delta_time)
        if next_scene_id is not None:
            self.switch_to(next_scene_id)

    def render(self, surface: pygame.Surface) -> None:
        self._current_scene.render(surface)
