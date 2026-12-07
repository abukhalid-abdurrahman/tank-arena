"""ResourceManager with the real assets: one cached instance per asset, clear errors, release on shutdown.

The other tests use ``FakeResources``; these check the real loader that
the fakes stand in for. Images are converted to the display's format, so a
tiny window on SDL's headless "dummy" driver is opened for this module.
"""

import pygame
import pytest

from paths import ASSETS_DIR
from resources.animation_atlas import layout_for
from resources.asset_catalog import AnimationSheetId, FontId, ImageId, MusicId, SpriteId
from resources.errors import AssetLoadError
from resources.resource_manager import ResourceManager


@pytest.fixture(autouse=True)
def headless_display(monkeypatch):
    monkeypatch.setenv("SDL_VIDEODRIVER", "dummy")
    pygame.display.init()
    pygame.font.init()
    pygame.display.set_mode((1, 1))
    yield
    pygame.display.quit()


@pytest.fixture
def resources():
    return ResourceManager(ASSETS_DIR)


def test_an_image_is_loaded_once_and_then_served_from_the_cache(resources):
    first = resources.get_image(SpriteId.BLUE_TANK)

    assert resources.get_image(SpriteId.BLUE_TANK) is first
    assert first.get_flags() & pygame.SRCALPHA  # converted with per-pixel alpha for fast blits


def test_fonts_are_cached_per_size(resources):
    small = resources.get_font(FontId.PRESS_START_2P, 12)

    assert resources.get_font(FontId.PRESS_START_2P, 12) is small
    assert resources.get_font(FontId.PRESS_START_2P, 24) is not small


def test_animation_frames_are_sliced_once_trimmed_to_their_visible_pixels(resources):
    sheet = AnimationSheetId.BULLET_IMPACT
    frames = resources.get_animation_frames(sheet)
    rects = layout_for(sheet).frames

    assert resources.get_animation_frames(sheet) is frames
    assert len(frames) == len(rects)
    assert all(frame.get_width() <= rect[2] and frame.get_height() <= rect[3] for frame, rect in zip(frames, rects))


def test_release_all_drops_the_cache_so_the_next_request_loads_again(resources):
    image = resources.get_image(ImageId.LOADING_SCREEN)

    resources.release_all()

    assert resources.get_image(ImageId.LOADING_SCREEN) is not image


def test_music_is_resolved_to_a_path_for_streaming_not_loaded(resources):
    path = resources.get_music_path(MusicId.BACKGROUND)

    assert path == ASSETS_DIR / MusicId.BACKGROUND.value and path.is_file()


@pytest.mark.parametrize(
    "request_asset",
    [
        lambda resources: resources.get_image(SpriteId.BLUE_TANK),
        lambda resources: resources.get_font(FontId.PRESS_START_2P, 12),
        lambda resources: resources.get_music_path(MusicId.BACKGROUND),
    ],
    ids=["image", "font", "music"],
)
def test_a_missing_file_fails_with_its_path(tmp_path, request_asset):
    with pytest.raises(AssetLoadError, match=f"not found: {tmp_path}"):
        request_asset(ResourceManager(tmp_path))


@pytest.mark.parametrize(
    "asset_id, request_asset",
    [
        (SpriteId.BLUE_TANK, lambda resources: resources.get_image(SpriteId.BLUE_TANK)),
        (FontId.PRESS_START_2P, lambda resources: resources.get_font(FontId.PRESS_START_2P, 12)),
    ],
    ids=["image", "font"],
)
def test_a_corrupt_file_fails_clearly_and_is_not_cached(tmp_path, asset_id, request_asset):
    corrupt = tmp_path / asset_id.value
    corrupt.parent.mkdir(parents=True)
    corrupt.write_bytes(b"not really an asset")
    resources = ResourceManager(tmp_path)

    for _ in range(2):  # a failure is not cached: the second request tries again and fails the same way
        with pytest.raises(AssetLoadError, match="Could not load asset"):
            request_asset(resources)
