"""One-time preparation of effect images from shared sprite assets.

These helpers run once per battle, never per frame. They return new
Surfaces, so the cached originals in the ResourceManager stay untouched.
"""

from typing import List, Tuple

import pygame

OPAQUE_ALPHA_THRESHOLD = 20
FULL_ALPHA = 255


def split_frames_by_gaps(sheet: pygame.Surface) -> List[pygame.Surface]:
    """Cut a horizontal sprite strip into frames separated by fully transparent columns.

    Works for sheets whose frames are not evenly spaced (like
    ``smoke_cloud.png``), so no per-sheet frame coordinates are needed.
    """
    width, height = sheet.get_size()
    occupied = [_column_has_pixels(sheet, x, height) for x in range(width)]
    frames: List[pygame.Surface] = []
    start = None
    for x, filled in enumerate(occupied + [False]):
        if filled and start is None:
            start = x
        elif not filled and start is not None:
            column_strip = sheet.subsurface(pygame.Rect(start, 0, x - start, height))
            frames.append(column_strip.subsurface(column_strip.get_bounding_rect(OPAQUE_ALPHA_THRESHOLD)).copy())
            start = None
    return frames


def scale_frames_to_largest(frames: List[pygame.Surface], largest_size: float, opacity: float) -> List[pygame.Surface]:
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


def _column_has_pixels(sheet: pygame.Surface, x: int, height: int) -> bool:
    return any(sheet.get_at((x, y)).a > OPAQUE_ALPHA_THRESHOLD for y in range(height))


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
