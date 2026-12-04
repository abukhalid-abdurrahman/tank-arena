"""Fitting images to the screen."""

from typing import Tuple

import pygame


def stretch_to_size(image: pygame.Surface, size: Tuple[int, int]) -> pygame.Surface:
    """Return a copy of ``image`` stretched to exactly ``size``.

    Scale once (when a scene is entered) and blit the result every frame:
    scaling is far too expensive to repeat 60 times per second.

    Enlarging uses nearest-neighbour scaling so pixel art stays crisp instead
    of blurry. Shrinking uses smoothscale, which averages pixels and avoids
    jagged edges.
    """
    if image.get_size() == size:
        return image
    is_enlarging = image.get_width() < size[0] or image.get_height() < size[1]
    return pygame.transform.scale(image, size) if is_enlarging else pygame.transform.smoothscale(image, size)
