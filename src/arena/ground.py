"""The arena floor: one seamless texture repeated under the whole world."""

from typing import Tuple

import pygame

# The floor has no transparency, so it is built in a format with no alpha channel at all.
OPAQUE_BIT_DEPTH = 24


def tile_texture(texture: pygame.Surface, world_size: Tuple[int, int], texture_size: int) -> pygame.Surface:
    """Build the whole floor once, as a single opaque surface the size of the world.

    The alternative, blitting the texture tile by tile every frame, does
    the same work 60 times a second. Baked once, drawing the floor is one
    opaque blit per frame (the cheapest kind: no alpha blending), whatever
    the texture size.

    The texture is scaled to ``texture_size`` first: the grass photo is
    1024 px, which would look blurry and huge at arena scale.

    Why an explicit 24-bit format instead of ``pygame.Surface(size)``: a
    plain Surface copies the *display's* pixel format. On macOS that format
    has an alpha channel, so the floor would start fully transparent, and
    blitting the grass onto it keeps the colors but leaves alpha at 0. The
    window would then show black instead of grass. A format without alpha
    cannot be transparent. It is then converted once to the display's
    format, because blitting between different formats converts every
    pixel again on every frame (measured: 0.5 ms instead of 0.07 ms).
    """
    tile = pygame.transform.smoothscale(texture, (texture_size, texture_size))
    floor = pygame.Surface(world_size, 0, OPAQUE_BIT_DEPTH)
    width, height = world_size
    for y in range(0, height, texture_size):
        for x in range(0, width, texture_size):
            floor.blit(tile, (x, y))
    # Converting needs an open window; tests build arenas without one.
    return floor.convert() if pygame.display.get_surface() is not None else floor
