"""Window icon loading from a Windows ``.ico`` file.

Modern .ico files store each resolution as an embedded PNG. SDL_image (used
by ``pygame.image.load``) only understands the older BMP-based entries and
fails with "Unsupported ICO bitmap format". The ICO container itself is tiny
and well documented, so we parse its directory, pick the largest PNG entry
and let pygame decode just that PNG.

``parse_ico`` is pure (bytes in, data out), so it is unit-tested without pygame.

ICO layout (all little-endian):
    header : reserved u16 (0), type u16 (1 = icon), image count u16
    entry  : width u8, height u8, palette size u8, reserved u8,
             color planes u16, bits per pixel u16, data size u32, data offset u32
"""

import io
import struct
from dataclasses import dataclass
from pathlib import Path
from typing import List

import pygame

import strings
from resources.errors import AssetLoadError

ICO_HEADER = struct.Struct("<HHH")
ICO_DIRECTORY_ENTRY = struct.Struct("<BBBBHHII")
ICO_RESERVED_VALUE = 0
ICO_ICON_TYPE = 1
# A dimension byte of 0 means 256 pixels, the largest size the format supports.
ICO_MAX_DIMENSION = 256
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
PNG_NAME_HINT = "icon.png"


class InvalidIcoError(ValueError):
    """Raised when bytes do not form a valid .ico file."""


@dataclass(frozen=True)
class IcoImage:
    """One resolution stored inside an .ico file."""

    width: int
    height: int
    data: bytes

    @property
    def is_png(self) -> bool:
        return self.data.startswith(PNG_SIGNATURE)

    @property
    def area(self) -> int:
        return self.width * self.height


def parse_ico(data: bytes) -> List[IcoImage]:
    """Split raw .ico bytes into the images it contains."""
    if len(data) < ICO_HEADER.size:
        raise InvalidIcoError("file is shorter than the ICO header")

    reserved, resource_type, image_count = ICO_HEADER.unpack_from(data, 0)
    if reserved != ICO_RESERVED_VALUE or resource_type != ICO_ICON_TYPE:
        raise InvalidIcoError("not an icon resource")

    directory_end = ICO_HEADER.size + image_count * ICO_DIRECTORY_ENTRY.size
    if len(data) < directory_end:
        raise InvalidIcoError("image directory is truncated")

    return [
        _read_entry(data, ICO_HEADER.size + index * ICO_DIRECTORY_ENTRY.size) for index in range(image_count)
    ]


def _read_entry(data: bytes, entry_offset: int) -> IcoImage:
    width, height, _palette, _reserved, _planes, _bpp, size, offset = ICO_DIRECTORY_ENTRY.unpack_from(
        data, entry_offset
    )
    if offset + size > len(data):
        raise InvalidIcoError("image data points past the end of the file")
    return IcoImage(
        width=width or ICO_MAX_DIMENSION,
        height=height or ICO_MAX_DIMENSION,
        data=data[offset : offset + size],
    )


def load_window_icon(path: Path) -> pygame.Surface:
    """Load the highest-resolution image of an .ico file as a pygame Surface.

    The largest image is used because the OS scales the icon for the title
    bar, taskbar and macOS Dock; downscaling looks far better than upscaling.
    """
    try:
        images = parse_ico(path.read_bytes())
    except FileNotFoundError as error:
        raise AssetLoadError(strings.ASSET_FILE_NOT_FOUND.format(path=path)) from error
    except InvalidIcoError as error:
        raise AssetLoadError(strings.ICO_INVALID.format(reason=error)) from error

    png_images = [image for image in images if image.is_png]
    try:
        if not png_images:
            # Legacy BMP-only icons are supported by SDL_image directly.
            return pygame.image.load(str(path))
        largest = max(png_images, key=lambda image: image.area)
        return pygame.image.load(io.BytesIO(largest.data), PNG_NAME_HINT)
    except pygame.error as error:
        raise AssetLoadError(strings.ASSET_DECODE_FAILED.format(path=path, reason=error)) from error
