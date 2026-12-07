"""Draws a fixed, pre-rendered image that stands on the ground at its owner's position."""

import pygame

from components.component import Component


class StaticImageComponent(Component):
    """An image that never rotates or scales: drawn with its bottom-center at the owner's position.

    Used for pre-rendered scenery such as a run of wall tiles. Anchoring the
    *bottom* edge, rather than the center as SpriteComponent does, makes
    the owner's position the point where the image meets the ground. That
    is exactly the depth used for Y-sorting (see ``game_objects.draw_order``),
    so a wall row is drawn in front of everything that stands above its
    bottom edge.

    Nothing is transformed at render time: the blit is the whole cost.
    """

    def __init__(self, image: pygame.Surface) -> None:
        super().__init__()
        self._image = image

    @property
    def image(self) -> pygame.Surface:
        return self._image

    def screen_rect(self) -> pygame.Rect:
        position = self.game_object.transform.position
        return self._image.get_rect(midbottom=(round(position.x), round(position.y)))

    def render(self, surface: pygame.Surface) -> None:
        surface.blit(self._image, self.screen_rect())
