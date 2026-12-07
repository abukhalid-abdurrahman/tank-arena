"""A list of buttons with one selected: the logic every menu in the game shares.

Pure logic, no pygame: which button is selected, what a navigation command
does to it, and what the menu reports back. Drawing is ``MenuView``'s job,
and turning player input into commands is ``MenuInputTranslator``'s. That
split is why the main menu and the pause menu navigate identically, and why
navigation is tested with plain function calls.
"""

from dataclasses import dataclass
from enum import Enum, auto
from typing import Generic, Optional, Sequence, Tuple, TypeVar

import strings
from resources.asset_catalog import SoundId
from settings import MenuSettings

ItemId = TypeVar("ItemId", bound=Enum)

# Left decreases an adjustable value, Right increases it.
DECREASE = -1
INCREASE = 1


class MenuCommand(Enum):
    """The logical UI actions. Menus understand only these, never keys or buttons."""

    UP = auto()
    DOWN = auto()
    LEFT = auto()
    RIGHT = auto()
    CONFIRM = auto()
    BACK = auto()


class MenuFeedback(Enum):
    """What just happened, so the screen can give feedback (a sound) without knowing menu rules."""

    NONE = auto()
    MOVED = auto()  # the selection changed
    ADJUSTED = auto()  # a value item was turned left or right
    CONFIRMED = auto()  # a button was pressed
    CANCELLED = auto()  # Back was pressed


@dataclass(frozen=True)
class MenuItem(Generic[ItemId]):
    """One button. ``adjustable`` items (a volume) also react to Left and Right."""

    item_id: ItemId
    label: str
    adjustable: bool = False


@dataclass(frozen=True)
class MenuResponse(Generic[ItemId]):
    """The result of one command: the feedback, and which item it concerns.

    ``item_id`` is set for CONFIRMED (the pressed button), ADJUSTED (the
    turned item, with ``step`` -1 or +1) and CANCELLED (the menu's back
    item, if it has one). The owner of the menu decides what that means;
    the menu itself never starts a match or quits the game.
    """

    feedback: MenuFeedback
    item_id: Optional[ItemId] = None
    step: int = 0


NOTHING: MenuResponse = MenuResponse(MenuFeedback.NONE)


class Menu(Generic[ItemId]):
    """Vertical button list. Up/Down move the selection (wrapping around), Confirm presses it.

    Back answers with ``back_item``: for the pause menu that is Resume,
    for a settings page it is "back to the main menu". A menu without a
    back item ignores Back.
    """

    def __init__(self, items: Sequence[MenuItem[ItemId]], back_item: Optional[ItemId] = None) -> None:
        if not items:
            raise ValueError(strings.MENU_EMPTY)
        self._items: Tuple[MenuItem[ItemId], ...] = tuple(items)
        self._back_item = back_item
        self._selected = 0

    @property
    def items(self) -> Tuple[MenuItem[ItemId], ...]:
        return self._items

    @property
    def selected_index(self) -> int:
        return self._selected

    @property
    def selected(self) -> MenuItem[ItemId]:
        return self._items[self._selected]

    def reset(self) -> None:
        """Select the first item again, e.g. every time the menu is opened."""
        self._selected = 0

    def handle(self, command: MenuCommand) -> MenuResponse[ItemId]:
        if command is MenuCommand.UP:
            return self._move(-1)
        if command is MenuCommand.DOWN:
            return self._move(1)
        if command in (MenuCommand.LEFT, MenuCommand.RIGHT):
            return self._adjust(DECREASE if command is MenuCommand.LEFT else INCREASE)
        if command is MenuCommand.CONFIRM:
            return MenuResponse(MenuFeedback.CONFIRMED, self.selected.item_id)
        if self._back_item is not None:  # MenuCommand.BACK
            return MenuResponse(MenuFeedback.CANCELLED, self._back_item)
        return NOTHING

    def _move(self, offset: int) -> MenuResponse[ItemId]:
        if len(self._items) == 1:
            return NOTHING
        # Wrapping lets a player reach the last button with one press up.
        self._selected = (self._selected + offset) % len(self._items)
        return MenuResponse(MenuFeedback.MOVED, self.selected.item_id)

    def _adjust(self, step: int) -> MenuResponse[ItemId]:
        if not self.selected.adjustable:
            return NOTHING
        return MenuResponse(MenuFeedback.ADJUSTED, self.selected.item_id, step)


def menu_sound(feedback: MenuFeedback, settings: MenuSettings) -> Optional[SoundId]:
    """The configured click for a piece of feedback; None when nothing happened."""
    sounds = {
        MenuFeedback.MOVED: settings.navigate_sound,
        MenuFeedback.ADJUSTED: settings.navigate_sound,
        MenuFeedback.CONFIRMED: settings.confirm_sound,
        MenuFeedback.CANCELLED: settings.back_sound,
    }
    return sounds.get(feedback)
