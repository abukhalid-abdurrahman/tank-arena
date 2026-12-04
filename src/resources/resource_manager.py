"""Central access point for loaded game assets.

``ResourceManager`` is the single owner of every Surface, Sound and Font in
the game. Gameplay code asks it for an asset by catalog id and always gets the
cached instance, so nothing is ever loaded from disk twice during gameplay.

Policy: assets are loaded lazily on first request (cache-aside). The loading
screen simply requests every heavy asset up front to warm the cache, which
means the manager needs no separate "preload" code path.
"""

from pathlib import Path
from typing import Tuple

import pygame

import strings
from resources.asset_cache import AssetCache
from resources.asset_catalog import FontId, ImageAsset, MusicId, SoundId
from resources.errors import AssetLoadError

FontKey = Tuple[FontId, int]


class ResourceManager:
    """Loads, caches and releases assets declared in the asset catalog."""

    def __init__(self, assets_root: Path) -> None:
        self._assets_root = assets_root
        self._images: AssetCache[ImageAsset, pygame.Surface] = AssetCache(self._load_image)
        self._sounds: AssetCache[SoundId, pygame.mixer.Sound] = AssetCache(self._load_sound)
        self._fonts: AssetCache[FontKey, pygame.font.Font] = AssetCache(self._load_font)

    def get_image(self, image_id: ImageAsset) -> pygame.Surface:
        """Return the image converted to the display's pixel format.

        Requires the display to be initialized (see ``_load_image``).
        """
        return self._images.get(image_id)

    def get_sound(self, sound_id: SoundId) -> pygame.mixer.Sound:
        """Return a decoded sound effect. Requires an initialized mixer."""
        return self._sounds.get(sound_id)

    def get_font(self, font_id: FontId, size: int) -> pygame.font.Font:
        """Return a font at the given point size; each size is cached separately."""
        return self._fonts.get((font_id, size))

    def get_music_path(self, music_id: MusicId) -> Path:
        """Return the path of a music track.

        Music is streamed by ``pygame.mixer.music`` rather than decoded into
        memory: the background track is ~10 MB of PCM data, which would waste
        memory and stretch the loading screen for no benefit.
        """
        return self._resolve(music_id.value)

    def release_all(self) -> None:
        """Release every cached asset, e.g. on shutdown."""
        self._images.clear()
        self._sounds.clear()
        self._fonts.clear()

    def _resolve(self, relative_path: str) -> Path:
        path = self._assets_root / relative_path
        if not path.is_file():
            raise AssetLoadError(strings.ASSET_FILE_NOT_FOUND.format(path=path))
        return path

    def _load_image(self, image_id: ImageAsset) -> pygame.Surface:
        path = self._resolve(image_id.value)
        try:
            # convert_alpha() re-encodes the pixels once into the display's
            # format. Without it pygame converts on *every* blit, which is one
            # of the most common causes of low FPS in pygame games.
            return pygame.image.load(str(path)).convert_alpha()
        except pygame.error as error:
            raise AssetLoadError(strings.ASSET_DECODE_FAILED.format(path=path, reason=error)) from error

    def _load_sound(self, sound_id: SoundId) -> pygame.mixer.Sound:
        path = self._resolve(sound_id.value)
        try:
            return pygame.mixer.Sound(str(path))
        except pygame.error as error:
            raise AssetLoadError(strings.ASSET_DECODE_FAILED.format(path=path, reason=error)) from error

    def _load_font(self, font_key: FontKey) -> pygame.font.Font:
        font_id, size = font_key
        path = self._resolve(font_id.value)
        try:
            return pygame.font.Font(str(path), size)
        except (pygame.error, OSError) as error:
            raise AssetLoadError(strings.ASSET_DECODE_FAILED.format(path=path, reason=error)) from error
