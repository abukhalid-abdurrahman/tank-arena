"""Rendering helpers and placeholder scenes; plain Surfaces need no window."""

import pygame
import pytest

from scenes.battle_scene import BattleScene
from ui.colors import BLACK, WHITE
from ui.image_scaling import stretch_to_size

SCREEN_SIZE = (1280, 720)


@pytest.mark.parametrize(
    "source_size",
    [(344, 192), (1672, 941), (1280, 720)],
    ids=["enlarge small pixel art", "shrink large image", "already screen sized"],
)
def test_stretch_to_size_returns_exact_target_size(source_size):
    assert stretch_to_size(pygame.Surface(source_size), SCREEN_SIZE).get_size() == SCREEN_SIZE


def test_stretch_to_size_reuses_image_that_already_fits():
    image = pygame.Surface(SCREEN_SIZE)

    assert stretch_to_size(image, SCREEN_SIZE) is image


def test_battle_scene_renders_a_black_screen():
    surface = pygame.Surface(SCREEN_SIZE)
    surface.fill(WHITE)

    BattleScene().render(surface)

    corners_and_center = [(0, 0), (1279, 719), (640, 360)]
    assert all(surface.get_at(point)[:3] == BLACK for point in corners_and_center)
