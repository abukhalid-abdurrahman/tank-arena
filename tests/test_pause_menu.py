"""The pause menu on its own: ownership, Back means Resume, a fresh selection on every opening, its sounds."""

import pygame
import pytest

from combat_fakes import FakeResources
from resources.asset_catalog import SoundId
from settings import MenuSettings
from settings.game_settings import MIN_WINDOW_HEIGHT, MIN_WINDOW_WIDTH
from ui.menu import MenuCommand
from ui.pause_menu import FRAME_IN_IMAGE, FRAME_SCALE, PauseChoice, PauseMenu

SCREEN_SIZE = (1280, 720)


def opened_by(owner_id):
    sounds = []
    menu = PauseMenu(FakeResources(), SCREEN_SIZE, MenuSettings(), sounds.append)
    menu.open(owner_id)
    return menu, sounds


@pytest.mark.parametrize(
    "commands, choice",
    [
        ((MenuCommand.CONFIRM,), PauseChoice.RESUME),
        ((MenuCommand.DOWN, MenuCommand.CONFIRM), PauseChoice.RESTART),
        ((MenuCommand.DOWN, MenuCommand.DOWN, MenuCommand.CONFIRM), PauseChoice.MAIN_MENU),
        ((MenuCommand.UP, MenuCommand.CONFIRM), PauseChoice.EXIT),
        ((MenuCommand.DOWN, MenuCommand.DOWN, MenuCommand.BACK), PauseChoice.RESUME),
    ],
    ids=["resume", "restart", "main menu", "exit (wrapping up)", "back is resume"],
)
def test_the_owner_chooses_with_up_down_and_fire(commands, choice):
    menu, _ = opened_by(2)

    results = [menu.handle(2, command) for command in commands]

    assert results[:-1] == [None] * (len(commands) - 1) and results[-1] is choice


def test_another_player_is_ignored_completely():
    menu, sounds = opened_by(1)

    assert [menu.handle(2, command) for command in (MenuCommand.DOWN, MenuCommand.CONFIRM, MenuCommand.BACK)] == [None] * 3
    assert menu.menu.selected.item_id is PauseChoice.RESUME and sounds == []


def test_every_opening_starts_on_resume():
    menu, _ = opened_by(1)
    menu.handle(1, MenuCommand.DOWN)
    menu.close()

    menu.open(2)

    assert (menu.owner_id, menu.menu.selected.item_id) == (2, PauseChoice.RESUME)


def test_a_closed_menu_accepts_nothing_and_draws_nothing():
    menu, _ = opened_by(1)
    menu.close()
    surface = pygame.Surface(SCREEN_SIZE)
    before = pygame.image.tobytes(surface, "RGB")

    menu.render(surface)

    assert menu.handle(1, MenuCommand.CONFIRM) is None
    assert pygame.image.tobytes(surface, "RGB") == before


def test_moving_and_choosing_click():
    menu, sounds = opened_by(1)

    menu.handle(1, MenuCommand.DOWN)
    menu.handle(1, MenuCommand.CONFIRM)

    assert sounds == [SoundId.MENU_NAVIGATION, SoundId.BUTTON_SELECTION]


def test_the_pause_frame_fits_the_smallest_window_the_settings_allow():
    frame_width, frame_height = FRAME_IN_IMAGE.width * FRAME_SCALE, FRAME_IN_IMAGE.height * FRAME_SCALE

    assert frame_width <= MIN_WINDOW_WIDTH and frame_height <= MIN_WINDOW_HEIGHT
