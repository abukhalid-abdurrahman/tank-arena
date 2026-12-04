"""Battle scene (Scene ID 1).

Placeholder: a black screen. Battle mechanics arrive in the next
development step.
"""

import pygame

from scenes.scene import Scene
from ui.colors import BLACK


class BattleScene(Scene):
    """Clears the screen to black every frame."""

    def render(self, surface: pygame.Surface) -> None:
        surface.fill(BLACK)
