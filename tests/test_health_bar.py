"""Health bar: geometry as a pure function, and drawing through the component."""

import pygame
import pytest
from pygame.math import Vector2

from components.component import Component
from components.health_bar_component import HealthBarComponent, health_bar_layout
from components.health_component import HealthComponent
from game_objects.game_object import GameObject
from game_objects.game_object_collection import GameObjectCollection
from settings import HealthBarSettings
from ui.colors import HEALTH_BAR_BACKGROUND, HEALTH_BAR_FILL, HEALTH_BAR_LOW_FILL

SETTINGS = HealthBarSettings(width=52, height=8, offset=40, border=1, low_health_fraction=0.3)
INNER_WIDTH = 50  # width minus a border on each side
CENTER = Vector2(200, 150)


def bar_owner(position=(200, 150), rotation=0.0, maximum=100.0):
    owner = GameObject(position=position, rotation=rotation)
    health = owner.add_component(HealthComponent(maximum))
    bar = owner.add_component(HealthBarComponent(health, SETTINGS))
    return owner, health, bar


@pytest.mark.parametrize(
    ("fraction", "expected_fill_width"),
    [(1.0, 50), (0.5, 25), (0.0, 0), (1.5, 50), (-0.5, 0)],
    ids=["full", "half", "empty", "above full is clamped", "below empty is clamped"],
)
def test_fill_width_matches_the_health_fraction(fraction, expected_fill_width):
    layout = health_bar_layout(CENTER, fraction, SETTINGS)

    assert layout.fill.width == expected_fill_width
    assert layout.fill.left == layout.frame.left + SETTINGS.border


def test_bar_is_centered_above_the_position():
    layout = health_bar_layout(CENTER, 1.0, SETTINGS)

    assert layout.frame.size == (52, 8)
    assert layout.frame.center == (200, 110)


@pytest.mark.parametrize(
    ("fraction", "expected_color"),
    [(1.0, HEALTH_BAR_FILL), (0.31, HEALTH_BAR_FILL), (0.3, HEALTH_BAR_LOW_FILL), (0.1, HEALTH_BAR_LOW_FILL)],
    ids=["full", "just above low", "at the low threshold", "low"],
)
def test_bar_turns_to_warning_color_when_health_is_low(fraction, expected_color):
    assert health_bar_layout(CENTER, fraction, SETTINGS).fill_color == expected_color


def test_bar_follows_the_owner_and_stays_above_it_whatever_its_rotation():
    owner, _, bar = bar_owner(rotation=0.0)
    upright = bar.layout.frame

    owner.transform.rotate(135)
    assert bar.layout.frame == upright

    owner.transform.translate(Vector2(30, -20))
    assert bar.layout.frame == upright.move(30, -20)


def test_bar_shrinks_after_damage():
    _, health, bar = bar_owner()
    surface = pygame.Surface((400, 300))

    health.take_damage(50)
    bar.game_object.render_overlay(surface)

    fill = bar.layout.fill
    assert fill.width == 25
    assert surface.get_at((fill.left, fill.centery))[:3] == HEALTH_BAR_FILL
    assert surface.get_at((fill.right + 1, fill.centery))[:3] == HEALTH_BAR_BACKGROUND


def test_bar_is_an_overlay_drawn_after_every_object_so_nothing_in_front_hides_it():
    owner, _, bar = bar_owner()
    wall_in_front = GameObject(position=owner.transform.position + Vector2(0, 200))
    wall_in_front.add_component(PaintOver(bar.layout.frame))
    collection = GameObjectCollection()
    collection.add(owner)
    collection.add(wall_in_front)  # deeper: drawn after the tank in the world pass
    surface = pygame.Surface((400, 300))

    collection.render(surface)

    assert surface.get_at(bar.layout.fill.midleft)[:3] == HEALTH_BAR_FILL


class PaintOver(Component):
    """Covers a rectangle with a solid color, like scenery standing in front of the tank."""

    def __init__(self, rect):
        super().__init__()
        self._rect = rect

    def render(self, surface):
        surface.fill((10, 20, 30), self._rect)


def test_bar_is_gone_once_its_owner_is_destroyed():
    owner, _, bar = bar_owner()
    collection = GameObjectCollection()
    collection.add(owner)
    frame = bar.layout.frame
    surface = pygame.Surface((400, 300))

    owner.destroy()
    collection.update(1 / 60)
    collection.render(surface)

    assert len(collection) == 0
    assert surface.get_at(frame.center)[:3] == (0, 0, 0)
