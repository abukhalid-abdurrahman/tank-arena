"""One-time preparation of effect images from shared sprite assets.

These helpers run once per battle, never per frame. They return new
Surfaces, so the cached originals in the ResourceManager stay untouched.
"""

from typing import List, Sequence, Tuple

import pygame

from resources.resource_manager import OPAQUE_ALPHA_THRESHOLD
from ui.colors import SHIELD_FILL, SHIELD_RIM

FULL_ALPHA = 255
SHIELD_FILL_ALPHA = 50
SHIELD_RIM_ALPHA = 200
SHIELD_RIM_WIDTH = 2


def scale_frames_to_largest(frames: Sequence[pygame.Surface], largest_size: float, opacity: float) -> List[pygame.Surface]:
    """Scale every frame by the same factor (keeping their relative sizes) and apply opacity."""
    biggest = max(max(frame.get_size()) for frame in frames)
    factor = largest_size / biggest
    return [_with_opacity(_scaled(frame, factor), opacity) for frame in frames]


def make_track_stamp(track_sprite: pygame.Surface, width: float, length: float, opacity: float) -> pygame.Surface:
    """A short piece of track imprint, ``width`` wide and ``length`` long (facing up)."""
    opaque = track_sprite.subsurface(track_sprite.get_bounding_rect(OPAQUE_ALPHA_THRESHOLD))
    # Take a slice of the source with the same proportions as the stamp, so the
    # track pattern is not squashed.
    source_height = max(1, min(opaque.get_height(), round(length * opaque.get_width() / width)))
    piece = opaque.subsurface(pygame.Rect(0, 0, opaque.get_width(), source_height))
    stamp = pygame.transform.smoothscale(piece, _size(width, length))
    return _with_opacity(stamp, opacity)


def make_shield_ring(radius: float) -> pygame.Surface:
    """A translucent bubble with a brighter rim, drawn around a shielded tank."""
    size = _size(2 * radius, 2 * radius)
    ring = pygame.Surface(size, pygame.SRCALPHA)
    center, pixel_radius = (size[0] // 2, size[1] // 2), round(radius)
    pygame.draw.circle(ring, (*SHIELD_FILL, SHIELD_FILL_ALPHA), center, pixel_radius)
    pygame.draw.circle(ring, (*SHIELD_RIM, SHIELD_RIM_ALPHA), center, pixel_radius, SHIELD_RIM_WIDTH)
    return ring


def _scaled(frame: pygame.Surface, factor: float) -> pygame.Surface:
    width, height = frame.get_size()
    return pygame.transform.smoothscale(frame, _size(width * factor, height * factor))


def _size(width: float, height: float) -> Tuple[int, int]:
    return max(1, round(width)), max(1, round(height))


def _with_opacity(image: pygame.Surface, opacity: float) -> pygame.Surface:
    # Multiply opacity into each pixel's alpha instead of using surface-level
    # set_alpha(): per-pixel alpha survives later rotation and scaling.
    result = image.copy()
    alpha = round(opacity * FULL_ALPHA)
    result.fill((FULL_ALPHA, FULL_ALPHA, FULL_ALPHA, alpha), special_flags=pygame.BLEND_RGBA_MULT)
    return result
