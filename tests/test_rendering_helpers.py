"""Rendering helpers; plain Surfaces need no window."""

import pygame
import pytest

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

