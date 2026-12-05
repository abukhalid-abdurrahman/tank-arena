"""SpriteComponent drawing, checked pixel by pixel on plain Surfaces (no window needed)."""

import pygame
import pytest

from components.sprite_component import SpriteComponent
from game_objects.game_object import GameObject
from ui.colors import BLACK, WHITE

CANVAS_SIZE = (200, 200)
CENTER = (100, 100)
# A wide, flat image makes rotation visible: 40 px wide, 10 px tall.
IMAGE_SIZE = (40, 10)


def white_image():
    image = pygame.Surface(IMAGE_SIZE, pygame.SRCALPHA)
    image.fill(WHITE)
    return image


def render(game_object):
    canvas = pygame.Surface(CANVAS_SIZE)
    canvas.fill(BLACK)
    game_object.render(canvas)
    return canvas


def is_white(canvas, point):
    return canvas.get_at(point)[:3] == WHITE


def sprite_object(**transform):
    game_object = GameObject(position=CENTER, **transform)
    game_object.add_component(SpriteComponent(white_image()))
    return game_object


def test_sprite_is_centered_on_position():
    canvas = render(sprite_object())

    assert is_white(canvas, (81, 100)) and is_white(canvas, (118, 100))
    assert not is_white(canvas, (78, 100)) and not is_white(canvas, (122, 100))


def test_rotation_turns_sprite_around_its_center():
    canvas = render(sprite_object(rotation=90))

    # The 40x10 image is now 10 wide and 40 tall, still centered on (100, 100).
    assert is_white(canvas, (100, 81)) and is_white(canvas, (100, 118))
    assert not is_white(canvas, (115, 100))


def test_scale_resizes_each_axis_independently():
    canvas = render(sprite_object(scale=(0.5, 2)))

    # 40x10 becomes 20x20 around the center.
    assert is_white(canvas, (91, 91)) and is_white(canvas, (108, 108))
    assert not is_white(canvas, (85, 100))


def test_rendering_follows_transform_changes():
    game_object = sprite_object()
    render(game_object)

    game_object.transform.translate((50, 0))
    canvas = render(game_object)

    assert is_white(canvas, (150, 100))
    assert not is_white(canvas, (100 - 15, 100))


@pytest.mark.parametrize("rotation", [0, 45, 90, 180])
def test_source_image_is_never_modified(rotation):
    image = white_image()
    game_object = GameObject(position=CENTER, rotation=rotation, scale=(0.5, 0.5))
    game_object.add_component(SpriteComponent(image))

    render(game_object)

    assert image.get_size() == IMAGE_SIZE


def test_inactive_object_is_not_drawn():
    game_object = sprite_object()
    game_object.set_active(False)

    assert not is_white(render(game_object), CENTER)
