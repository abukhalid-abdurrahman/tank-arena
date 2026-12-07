"""A persistent layer for marks painted on the ground (track marks, later scorch marks)."""

from typing import Tuple

import pygame
from pygame.math import Vector2

# Fully transparent: a cleared layer shows the floor underneath unchanged.
NO_MARKS = (0, 0, 0, 0)


class GroundDecals:
    """Marks are *baked* into one world-sized image instead of being kept as objects.

    A long battle leaves thousands of track imprints. As separate objects
    they would cost memory and a blit each, every frame, forever. Painted
    into a single surface, an imprint costs one small blit when it is made
    and nothing afterwards. Drawing the whole layer is one blit per frame
    no matter how many marks exist. The trade-off: individual marks can't
    fade or move later, which ground marks don't need.
    """

    def __init__(self, size: Tuple[int, int]) -> None:
        self._surface = pygame.Surface(size, pygame.SRCALPHA)

    def stamp(self, image: pygame.Surface, center: Vector2, rotation_degrees: float) -> None:
        """Paint ``image`` centered at ``center``, rotated clockwise by ``rotation_degrees``."""
        rotated = pygame.transform.rotate(image, -rotation_degrees)
        self._surface.blit(rotated, rotated.get_rect(center=(round(center.x), round(center.y))))

    def clear(self) -> None:
        """Wipe every mark, e.g. so a new round starts on untouched ground."""
        self._surface.fill(NO_MARKS)

    def render(self, surface: pygame.Surface) -> None:
        surface.blit(self._surface, (0, 0))

    @property
    def surface(self) -> pygame.Surface:
        return self._surface
