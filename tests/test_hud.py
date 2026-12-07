"""The HUD: what it shows for given game values, where, which sections, and that it reuses its resources."""

import pygame
import pytest

from battle.player_status import PlayerStatus
from combat_fakes import FakeResources
from settings import HudSettings
from status.status_effect import StatusEffectId, StatusEffectTimer
from ui.hud import Hud, HudSection, MatchInfo, hud_layout, match_texts, player_view

SCREEN_SIZE = (1280, 720)
SETTINGS = HudSettings()
LOW = SETTINGS.low_health_fraction
SPEED, SHIELD = StatusEffectId.SPEED_BOOST, StatusEffectId.SHIELD


def status(player_id=1, health=100.0, ammunition=30, effects=(), destroyed=False):
    if destroyed:
        return PlayerStatus(player_id, 0.0, 0.0, 0, 0, (), is_destroyed=True)
    return PlayerStatus(player_id, health, 100.0, ammunition, 30, tuple(effects), is_destroyed=False)


# --- What a player's panel shows ---------------------------------------------------------


@pytest.mark.parametrize(
    "health, text, fraction, is_low",
    [
        (100.0, "100/100", 1.0, False),
        (75.0, "75/100", 0.75, False),
        (30.0, "30/100", 0.3, True),
        (0.4, "1/100", 0.004, True),
    ],
    ids=["full", "damaged", "low", "almost dead still reads alive"],
)
def test_health_shows_current_and_maximum_and_turns_low(health, text, fraction, is_low):
    view = player_view(status(health=health), LOW)

    assert (view.health_text, view.health_is_low) == (text, is_low)
    assert view.health_fraction == pytest.approx(fraction)


@pytest.mark.parametrize("player_id, label", [(1, "P1"), (2, "P2")])
def test_each_panel_names_its_player(player_id, label):
    assert player_view(status(player_id), LOW).label == label


def test_a_destroyed_player_is_shown_as_destroyed_with_an_empty_bar():
    view = player_view(status(destroyed=True), LOW)

    assert (view.is_destroyed, view.health_text, view.health_fraction, view.effects) == (True, "DESTROYED", 0.0, ())


@pytest.mark.parametrize(
    "ammunition, text, is_empty", [(30, "30", False), (1, "1", False), (0, "EMPTY", True)]
)
def test_ammunition_shows_the_count_or_empty(ammunition, text, is_empty):
    view = player_view(status(ammunition=ammunition), LOW)

    assert (view.ammunition_text, view.ammunition_is_empty) == (text, is_empty)


def test_active_bonuses_show_whole_seconds_left_in_collection_order():
    effects = (StatusEffectTimer(SPEED, 4.2, 6.0), StatusEffectTimer(SHIELD, 0.1, 5.0))

    view = player_view(status(effects=effects), LOW)

    assert [(effect.effect_id, effect.seconds_text) for effect in view.effects] == [(SPEED, "5"), (SHIELD, "1")]
    assert view.effects[0].fraction_left == pytest.approx(0.7)


@pytest.mark.parametrize(
    "info, round_text, scores",
    [
        (MatchInfo(1, 5, (0, 0)), "ROUND 1/5", ("0", "0")),
        (MatchInfo(5, 5, (3, 1)), "ROUND 5/5", ("3", "1")),
    ],
)
def test_the_match_panel_shows_round_of_total_and_both_scores(info, round_text, scores):
    assert match_texts(info) == (round_text, scores)


# --- Layout ------------------------------------------------------------------------------


def test_the_panels_sit_in_a_strip_along_the_top_without_overlapping():
    layout = hud_layout(SCREEN_SIZE[0], SETTINGS)
    left, right = layout.player_panels
    screen = pygame.Rect((0, 0), SCREEN_SIZE)

    assert all(screen.contains(rect) for rect in (left, right, layout.match_panel))
    assert left.right < layout.match_panel.left and layout.match_panel.right < right.left
    assert max(rect.bottom for rect in (left, right, layout.match_panel)) <= SETTINGS.margin + SETTINGS.panel_height
    assert layout.match_panel.centerx == SCREEN_SIZE[0] // 2


# --- Drawing -----------------------------------------------------------------------------


def drawn(sections, players=(status(1), status(2))):
    hud = Hud(FakeResources(), SCREEN_SIZE, SETTINGS)
    surface = pygame.Surface(SCREEN_SIZE)
    surface.fill((0, 0, 0))
    hud.render(surface, MatchInfo(2, 5, (1, 0)), players, sections)
    return hud.layout, surface


def is_drawn(surface, rect):
    """Anything but the black background along the panel's middle line."""
    return any(surface.get_at((x, rect.centery))[:3] != (0, 0, 0) for x in range(rect.left, rect.right, 4))


@pytest.mark.parametrize(
    "sections, match_drawn, players_drawn",
    [
        (HudSection.ALL, True, True),
        (HudSection.MATCH | HudSection.HEALTH, True, True),
        (HudSection.MATCH, True, False),
        (HudSection.NONE, False, False),
    ],
)
def test_only_the_requested_sections_are_drawn(sections, match_drawn, players_drawn):
    layout, surface = drawn(sections)

    assert is_drawn(surface, layout.match_panel) is match_drawn
    assert [is_drawn(surface, rect) for rect in layout.player_panels] == [players_drawn] * 2


def test_drawing_frame_after_frame_loads_nothing_and_renders_no_new_text():
    resources = FakeResources()
    hud = Hud(resources, SCREEN_SIZE, SETTINGS)
    surface = pygame.Surface(SCREEN_SIZE)
    players = (status(1, effects=(StatusEffectTimer(SHIELD, 3.0, 5.0),)), status(2, ammunition=0))
    hud.render(surface, MatchInfo(1, 5, (0, 0)), players, HudSection.ALL)
    requests, texts = len(resources.image_requests), hud.rendered_text_count

    for _ in range(120):
        hud.render(surface, MatchInfo(1, 5, (0, 0)), players, HudSection.ALL)

    assert len(resources.image_requests) == requests
    assert hud.rendered_text_count == texts
