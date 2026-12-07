"""The shield bubble: shown while the shield lasts, blinking in its last second."""

import pygame
import pytest

from components.shield_indicator_component import ShieldIndicatorComponent, shield_is_visible
from components.status_effects_component import StatusEffectsComponent
from effects.effect_images import make_shield_ring
from game_objects.game_object import GameObject
from status.status_effect import StatusEffect, StatusEffectId

CENTER = (100, 100)


@pytest.mark.parametrize(
    ("remaining", "visible"),
    [(0.0, False), (3.0, True), (1.05, True), (0.95, False), (0.85, True), (0.75, False)],
    ids=["no shield", "plenty left", "just before warning", "blink off", "blink on", "blink off again"],
)
def test_shield_visibility(remaining, visible):
    assert shield_is_visible(remaining) is visible


def shielded_object(shielded):
    owner = GameObject(position=CENTER)
    status = owner.add_component(StatusEffectsComponent())
    owner.add_component(ShieldIndicatorComponent(status, make_shield_ring(30)))
    if shielded:
        status.apply(StatusEffect(StatusEffectId.SHIELD, duration=5.0))
    return owner


@pytest.mark.parametrize("shielded", [True, False], ids=["shielded", "unshielded"])
def test_the_bubble_is_drawn_only_while_shielded(shielded):
    surface = pygame.Surface((200, 200))

    shielded_object(shielded).render(surface)

    rim = surface.get_at((CENTER[0] + 29, CENTER[1]))
    assert (rim[:3] != (0, 0, 0)) is shielded
