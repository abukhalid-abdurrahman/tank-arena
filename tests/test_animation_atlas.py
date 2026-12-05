"""The atlas must describe the real sheet files: every frame inside the image and visible."""

import pygame
import pytest

from paths import ASSETS_DIR
from resources.animation_atlas import ANIMATION_LAYOUTS, layout_for
from resources.asset_catalog import AnimationSheetId


def test_every_animation_sheet_has_a_layout():
    assert set(ANIMATION_LAYOUTS) == set(AnimationSheetId)


@pytest.mark.parametrize("sheet_id", list(AnimationSheetId), ids=lambda sheet: sheet.name)
def test_frames_lie_inside_the_sheet_and_contain_pixels(sheet_id):
    sheet = pygame.image.load(str(ASSETS_DIR / sheet_id.value))
    sheet_rect = sheet.get_rect()

    for frame in layout_for(sheet_id).frames:
        frame_rect = pygame.Rect(frame)
        assert sheet_rect.contains(frame_rect), frame
        assert sheet.subsurface(frame_rect).get_bounding_rect().width > 0, frame


@pytest.mark.parametrize("sheet_id", list(AnimationSheetId), ids=lambda sheet: sheet.name)
def test_frames_of_one_row_do_not_overlap(sheet_id):
    rects = [pygame.Rect(frame) for frame in layout_for(sheet_id).frames]

    for index, rect in enumerate(rects):
        assert rect.collidelist(rects[index + 1:]) == -1
