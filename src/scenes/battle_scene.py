"""Battle scene (Scene ID 1).

Current state: both players' tanks stand at their configured spawn points
on a black arena. Input, movement and combat arrive in later steps.
"""

from typing import Optional, Tuple

import pygame

from game_objects.game_object_collection import GameObjectCollection
from game_objects.tank import Tank
from game_objects.tank_factory import create_tank
from resources.resource_manager import ResourceManager
from scenes.scene import Scene
from scenes.scene_id import SceneId
from settings import BattleSettings
from ui.colors import BLACK


class BattleScene(Scene):
    """Spawns the configured tanks and runs the game objects' frame cycle.

    The scene coordinates: it decides *which* objects exist and *when* they
    update and draw. *How* a tank is drawn or positioned lives in its
    components, so no tank-specific logic appears here.
    """

    def __init__(self, resources: ResourceManager, settings: BattleSettings) -> None:
        self._resources = resources
        self._settings = settings
        self._game_objects = GameObjectCollection()

    @property
    def tanks(self) -> Tuple[Tank, ...]:
        return tuple(game_object for game_object in self._game_objects if isinstance(game_object, Tank))

    def on_enter(self) -> None:
        for player in self._settings.players:
            self._game_objects.add(create_tank(player, self._settings.tank, self._resources))

    def on_exit(self) -> None:
        self._game_objects.destroy_all()

    def update(self, delta_time: float) -> Optional[SceneId]:
        self._game_objects.update(delta_time)
        return None

    def render(self, surface: pygame.Surface) -> None:
        surface.fill(BLACK)
        self._game_objects.render(surface)
