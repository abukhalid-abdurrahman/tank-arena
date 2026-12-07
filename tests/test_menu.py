"""Menu logic shared by every menu: selection, wrapping, confirm, back, adjustable items, feedback sounds."""

from enum import Enum, auto

import pytest

from resources.asset_catalog import SoundId
from settings import MenuSettings
from ui.menu import Menu, MenuCommand, MenuFeedback, MenuItem, MenuResponse, menu_sound

UP, DOWN, LEFT, RIGHT, CONFIRM, BACK = (
    MenuCommand.UP,
    MenuCommand.DOWN,
    MenuCommand.LEFT,
    MenuCommand.RIGHT,
    MenuCommand.CONFIRM,
    MenuCommand.BACK,
)


class Item(Enum):
    PLAY = auto()
    VOLUME = auto()
    QUIT = auto()


ITEMS = (MenuItem(Item.PLAY, "PLAY"), MenuItem(Item.VOLUME, "VOLUME", adjustable=True), MenuItem(Item.QUIT, "QUIT"))


def menu_after(*commands, back_item=None):
    menu = Menu(ITEMS, back_item=back_item)
    for command in commands:
        menu.handle(command)
    return menu


def test_a_new_menu_selects_its_first_item():
    assert menu_after().selected.item_id is Item.PLAY


@pytest.mark.parametrize(
    "commands, selected",
    [
        ((DOWN,), Item.VOLUME),
        ((DOWN, DOWN), Item.QUIT),
        ((DOWN, DOWN, DOWN), Item.PLAY),
        ((UP,), Item.QUIT),
        ((DOWN, UP), Item.PLAY),
        ((LEFT, RIGHT), Item.PLAY),
    ],
    ids=["down", "down twice", "wraps to the top", "up wraps to the bottom", "down and back up", "sideways does not move"],
)
def test_up_and_down_move_the_selection_and_wrap_around(commands, selected):
    assert menu_after(*commands).selected.item_id is selected


def test_moving_reports_the_newly_selected_item():
    assert Menu(ITEMS).handle(DOWN) == MenuResponse(MenuFeedback.MOVED, Item.VOLUME)


def test_confirm_reports_the_selected_item_and_keeps_the_selection():
    menu = menu_after(DOWN, DOWN)

    assert menu.handle(CONFIRM) == MenuResponse(MenuFeedback.CONFIRMED, Item.QUIT)
    assert menu.selected.item_id is Item.QUIT


@pytest.mark.parametrize("command, step", [(LEFT, -1), (RIGHT, 1)])
def test_left_and_right_adjust_an_adjustable_item(command, step):
    menu = menu_after(DOWN)

    assert menu.handle(command) == MenuResponse(MenuFeedback.ADJUSTED, Item.VOLUME, step)


def test_left_and_right_do_nothing_on_a_plain_button():
    assert Menu(ITEMS).handle(RIGHT).feedback is MenuFeedback.NONE


def test_back_answers_with_the_back_item_whatever_is_selected():
    menu = menu_after(DOWN, back_item=Item.QUIT)

    assert menu.handle(BACK) == MenuResponse(MenuFeedback.CANCELLED, Item.QUIT)


def test_a_menu_without_a_back_item_ignores_back():
    assert Menu(ITEMS).handle(BACK).feedback is MenuFeedback.NONE


def test_reset_selects_the_first_item_again():
    menu = menu_after(DOWN, DOWN)

    menu.reset()

    assert menu.selected_index == 0


def test_a_single_item_menu_cannot_move():
    menu = Menu(ITEMS[:1])

    assert menu.handle(DOWN).feedback is MenuFeedback.NONE and menu.selected_index == 0


def test_a_menu_needs_items():
    with pytest.raises(ValueError):
        Menu(())


@pytest.mark.parametrize(
    "feedback, sound",
    [
        (MenuFeedback.MOVED, SoundId.MENU_NAVIGATION),
        (MenuFeedback.ADJUSTED, SoundId.MENU_NAVIGATION),
        (MenuFeedback.CONFIRMED, SoundId.BUTTON_SELECTION),
        (MenuFeedback.CANCELLED, SoundId.MENU_NAVIGATION),
        (MenuFeedback.NONE, None),
    ],
)
def test_each_kind_of_feedback_has_its_configured_sound(feedback, sound):
    assert menu_sound(feedback, MenuSettings()) is sound
