"""The main menu scene: navigation, Start Game, the settings page, Exit, sounds and cleanup."""

import pygame
import pytest

from audio_fakes import make_mixer
from combat_fakes import FakeResources
from input_fakes import FakeInputSystem
from input_system.actions import InputAction
from resources.asset_catalog import SoundId
from scenes.main_menu_scene import MainMenuScene
from scenes.scene_id import SceneId
from settings import MenuSettings
from ui.main_menu import MainMenuItem, MainMenuPage, stepped_volume

SCREEN_SIZE = (1280, 720)
FRAME = 1 / 60


class MenuRig:
    """An entered MainMenuScene with fake input, assets and mixer."""

    def __init__(self):
        self.input = FakeInputSystem()
        self.mixer, self.backend = make_mixer(effects_volume=0.5, music_volume=0.3)
        self.resources = FakeResources()
        self.quit_requests = 0
        self.scene = MainMenuScene(
            self.resources, SCREEN_SIZE, MenuSettings(), self.input, (1, 2), self.mixer, self._quit
        )
        self.scene.on_enter()

    def _quit(self):
        self.quit_requests += 1

    @property
    def menu(self):
        return self.scene.menu

    @property
    def selected(self):
        return self.menu.menu.selected.item_id

    def tap(self, action, player_id=1):
        self.input.player(player_id).apply({InputAction[action]: 1.0})
        self.input.player(player_id).apply({})

    def push(self, action, value, player_id=1):
        self.input.player(player_id).apply({InputAction[action]: value})
        self.input.player(player_id).apply({})

    def down(self, player_id=1):
        self.push("MOVE", -1.0, player_id)


def test_the_menu_opens_on_its_main_page_with_start_game_selected():
    rig = MenuRig()

    assert (rig.menu.page, rig.selected) == (MainMenuPage.MAIN, MainMenuItem.START_GAME)
    assert [item.item_id for item in rig.menu.menu.items] == [
        MainMenuItem.START_GAME,
        MainMenuItem.SETTINGS,
        MainMenuItem.EXIT,
    ]


def test_either_player_can_navigate():
    rig = MenuRig()

    rig.down(player_id=1)
    rig.down(player_id=2)

    assert rig.selected is MainMenuItem.EXIT


def test_start_game_switches_to_a_new_battle():
    rig = MenuRig()
    assert rig.scene.update(FRAME) is None

    rig.tap("SHOOT")

    assert rig.scene.update(FRAME) is SceneId.BATTLE


def test_exit_asks_the_application_to_quit():
    rig = MenuRig()
    rig.down()
    rig.down()

    rig.tap("SHOOT")

    assert rig.quit_requests == 1 and rig.scene.update(FRAME) is None


def test_navigation_and_confirmation_play_the_menu_sounds():
    rig = MenuRig()

    rig.down()
    rig.tap("SHOOT")

    assert [channel.sound for channel in rig.backend.channels] == [SoundId.MENU_NAVIGATION, SoundId.BUTTON_SELECTION]


def test_back_on_the_main_page_does_nothing():
    rig = MenuRig()

    rig.tap("PAUSE")

    assert (rig.menu.page, rig.selected, rig.scene.update(FRAME)) == (MainMenuPage.MAIN, MainMenuItem.START_GAME, None)


# --- Settings page --------------------------------------------------------------------


def open_settings():
    rig = MenuRig()
    rig.down()
    rig.tap("SHOOT")
    return rig


def test_settings_opens_its_own_page():
    rig = open_settings()

    assert (rig.menu.page, rig.selected) == (MainMenuPage.SETTINGS, MainMenuItem.MUSIC_VOLUME)


def test_left_and_right_change_the_music_and_effects_volumes_live():
    rig = open_settings()

    rig.push("ROTATE", 1.0)
    rig.down()
    rig.push("ROTATE", -1.0)
    rig.push("ROTATE", -1.0)

    assert rig.mixer.music_volume == pytest.approx(0.4)
    assert rig.mixer.effects_volume == pytest.approx(0.3)


def test_sound_can_be_switched_off_and_on():
    rig = open_settings()
    rig.down()
    rig.down()

    rig.tap("SHOOT")
    muted = rig.mixer.is_muted
    rig.push("ROTATE", 1.0)

    assert muted and not rig.mixer.is_muted


@pytest.mark.parametrize("how", ["back button", "pause button"])
def test_back_returns_to_the_main_page(how):
    rig = open_settings()

    if how == "back button":
        for _ in range(3):
            rig.down()
        rig.tap("SHOOT")
    else:
        rig.tap("PAUSE")

    assert (rig.menu.page, rig.selected) == (MainMenuPage.MAIN, MainMenuItem.START_GAME)


@pytest.mark.parametrize(
    "volume, direction, expected",
    [(0.5, 1, 0.6), (0.3, -1, 0.2), (1.0, 1, 1.0), (0.0, -1, 0.0), (0.35, 1, 0.4), (0.35, -1, 0.3), (0.04, -1, 0.0)],
    ids=["up", "down", "capped at full", "capped at silent", "off-grid up", "off-grid down", "never below zero"],
)
def test_a_volume_step_snaps_to_the_grid_and_stays_within_range(volume, direction, expected):
    assert stepped_volume(volume, 0.1, direction) == pytest.approx(expected)


def test_ten_steps_up_from_silence_land_exactly_on_full_volume():
    volume = 0.0
    for _ in range(10):
        volume = stepped_volume(volume, 0.1, 1)

    assert volume == 1.0


# --- Lifecycle ------------------------------------------------------------------------


def test_the_menu_draws_the_background_buttons_and_title_with_cached_assets():
    rig = MenuRig()
    surface = pygame.Surface(SCREEN_SIZE)
    rig.scene.render(surface)
    requests = len(rig.resources.image_requests)

    for _ in range(60):
        rig.scene.render(surface)

    assert len(rig.resources.image_requests) == requests


def test_leaving_the_menu_drops_its_input_subscriptions():
    rig = MenuRig()

    rig.scene.on_exit()
    rig.tap("SHOOT")

    assert [rig.input.player(player).listener_count for player in (1, 2)] == [0, 0]
    assert rig.quit_requests == 0
