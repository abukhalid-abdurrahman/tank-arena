"""Main menu scene (Scene ID 0).

Placeholder: shows the menu background only. Buttons and navigation arrive
in a later development step.
"""

from typing import Optional, Tuple

import pygame

from resources.asset_catalog import ImageId, MusicId
from resources.resource_manager import ResourceManager
from scenes.scene import Scene
from ui.image_scaling import stretch_to_size


class MainMenuScene(Scene):
    """Displays ``main_menu.png`` stretched across the screen, with the background music."""

    music = MusicId.BACKGROUND

    def __init__(self, resources: ResourceManager, screen_size: Tuple[int, int]) -> None:
        self._resources = resources
        self._screen_size = screen_size
        self._background: Optional[pygame.Surface] = None

    def on_enter(self) -> None:
        # The image is already in the cache (warmed by the loading screen);
        # only the scaled copy is created here, once per visit.
        self._background = stretch_to_size(self._resources.get_image(ImageId.MAIN_MENU), self._screen_size)

    def on_exit(self) -> None:
        # The scaled copy is owned by this scene, so it is dropped on exit.
        # The original stays cached in the ResourceManager.
        self._background = None

    def render(self, surface: pygame.Surface) -> None:
        surface.blit(self._background, (0, 0))
