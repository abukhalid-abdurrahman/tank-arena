"""The whole application flow, headless: loading -> main menu -> match -> pause -> five rounds -> menu -> new match.

Scenes are assembled exactly like ``main.py`` does (factories in a
SceneManager, one ApplicationLifetime), with fake assets, input and
mixer. Each numbered step matches the integration checklist of the UI
specification.
"""

import dataclasses
import random
from functools import partial

import pytest
from pygame.math import Vector2

from application import ApplicationLifetime
from arena_fixtures import OPEN_LEVEL
from audio_fakes import make_mixer
from battle_fixtures import QUICK_ROUNDS, SCREEN_SIZE
from bonuses.bonus import Bonus
from bonuses.bonus_type import BonusType
from combat_fakes import FakeResources
from components.health_component import HealthComponent
from input_fakes import FakeInputSystem
from input_system.actions import InputAction
from scenes.battle_scene import BattleScene
from scenes.battle_states import BattleStateId
from scenes.main_menu_scene import MainMenuScene
from scenes.scene import Scene
from scenes.scene_id import SceneId
from scenes.scene_manager import SceneManager
from settings import BattleSettings, BonusSettings, MatchSettings, TankSettings, UiSettings
from status.status_effect import StatusEffectId
from ui.hud import HudSection
from ui.main_menu import MainMenuItem

FRAME = 1 / 60
START_COUNTDOWN, ROUND_COUNTDOWN = 2.0, 1.0
ONE_HIT = dataclasses.replace(TankSettings(), max_health=TankSettings().weapon.projectile.damage)
SHIELDS_ONLY = BonusSettings(pool=(BonusType.SHIELD,), max_active=1, initial_delay=0.3, lifetime=30.0)
SETTINGS = BattleSettings(
    tank=ONE_HIT,
    match=MatchSettings(total_rounds=5, start_countdown=START_COUNTDOWN),
    rounds=dataclasses.replace(QUICK_ROUNDS, countdown_duration=ROUND_COUNTDOWN),
    bonuses=SHIELDS_ONLY,
)


class FinishedLoading(Scene):
    """Stands in for the loading screen: done on its first update."""

    def update(self, delta_time):
        return SceneId.MAIN_MENU

    def render(self, surface):
        pass


class App:
    def __init__(self):
        self.input = FakeInputSystem()
        self.mixer, self.backend = make_mixer()
        self.lifetime = ApplicationLifetime()
        resources, ui = FakeResources(), UiSettings()
        factories = {
            SceneId.MAIN_MENU: partial(
                MainMenuScene, resources, SCREEN_SIZE, ui.menu, self.input, (1, 2), self.mixer, self.lifetime.request_quit
            ),
            SceneId.BATTLE: partial(
                BattleScene,
                resources,
                SETTINGS,
                self.input,
                SCREEN_SIZE,
                self.mixer,
                OPEN_LEVEL,
                ui,
                self.lifetime.request_quit,
                rng=random.Random(3),
            ),
        }
        self.scenes = SceneManager(factories, initial_scene=FinishedLoading(), music=self.mixer)

    @property
    def scene(self):
        return self.scenes.current_scene

    def frame(self):
        self.scenes.update(FRAME)

    def run_until(self, condition, limit_seconds=30.0):
        for _ in range(round(limit_seconds / FRAME)):
            if condition():
                return
            self.frame()
        raise AssertionError("condition not reached in time")

    def tap(self, action, player_id=1):
        self.input.player(player_id).apply({InputAction[action]: 1.0})
        self.input.player(player_id).apply({})

    def navigate(self, direction, player_id=1):
        self.input.player(player_id).apply({InputAction.MOVE: float(direction)})
        self.input.player(player_id).apply({})

    def state(self):
        return self.scene.state

    def tank(self, player_id):
        return next(tank for tank in self.scene.battlefield.tanks if tank.player_id == player_id)


def win_round(app, winner):
    """Fire one shell across the open arena; it destroys the one-hit tank opposite."""
    app.run_until(lambda: app.state() is BattleStateId.BATTLE)
    app.input.player(winner).apply({InputAction.SHOOT: 1.0})  # the weapon polls: hold it for a frame
    app.frame()
    app.input.player(winner).apply({})
    app.run_until(lambda: app.state() is not BattleStateId.BATTLE)


def start_match(app):
    app.tap("SHOOT")  # Start Game is selected when the menu opens
    app.frame()
    assert isinstance(app.scene, BattleScene)


def test_the_complete_application_flow():
    app = App()

    # 1-3. Start, finish loading, show the main menu.
    app.frame()
    assert isinstance(app.scene, MainMenuScene)

    # 4. Navigate the menu.
    app.navigate(-1)
    app.navigate(1)
    assert app.scene.menu.menu.selected.item_id is MainMenuItem.START_GAME

    # 5-6. Start a new match: round 1 counts down the longer match countdown.
    start_match(app)
    app.frame()
    app.frame()
    match = app.scene.match
    assert app.state() is BattleStateId.COUNTDOWN and match.current_round.number == 1
    assert match.current_round.time_left_in_phase == pytest.approx(START_COUNTDOWN, abs=2 * FRAME)

    # 7-8. Round 1 starts; the battle shows the full HUD.
    app.run_until(lambda: app.state() is BattleStateId.BATTLE)
    assert app.scene.flow.current.hud_sections == HudSection.ALL

    # 9. Collect a bonus: its indicator appears for its owner only.
    app.run_until(lambda: any(isinstance(obj, Bonus) and not obj.is_destroyed for obj in app.scene.battlefield.game_objects))
    bonus = next(obj for obj in app.scene.battlefield.game_objects if isinstance(obj, Bonus))
    app.tank(1).transform.position = bonus.transform.position - Vector2(80, 0)
    app.input.player(1).apply({InputAction.MOVE: 1.0})
    app.run_until(lambda: bonus.is_destroyed, limit_seconds=3.0)
    app.input.player(1).apply({})
    statuses = {status.player_id: status for status in app.scene.battlefield.player_statuses()}
    assert [effect.effect_id for effect in statuses[1].effects] == [StatusEffectId.SHIELD]
    assert statuses[2].effects == ()

    # 10-11. Pause and resume; nothing changed in between.
    app.tap("PAUSE")
    app.frame()
    frozen = app.scene.battlefield.player_statuses(), tuple(app.tank(1).transform.position)
    for _ in range(60):
        app.frame()
    assert app.state() is BattleStateId.PAUSED
    assert (app.scene.battlefield.player_statuses(), tuple(app.tank(1).transform.position)) == frozen
    app.tap("PAUSE")
    app.frame()
    assert app.state() is BattleStateId.BATTLE

    # 12-13. Complete the round: score and round result.
    app.tank(2).get_component(HealthComponent).take_damage(SETTINGS.tank.max_health)
    app.run_until(lambda: app.state() is BattleStateId.ROUND_END)
    app.run_until(lambda: match.completed_rounds == 1)
    assert dict(match.scores) == {1: 1, 2: 0}

    # 14-16. The next rounds, all five, and the match result.
    app.run_until(lambda: match.current_round.number == 2)
    for winner in (2, 1, 2, 1):
        win_round(app, winner)
    app.run_until(lambda: app.state() is BattleStateId.MATCH_END)
    assert match.result.winner == 1 and dict(match.result.scores) == {1: 3, 2: 2}

    # Continue to the main menu once the result has been seen.
    app.run_until(lambda: app.scene.flow.current.accepts_continue)
    app.tap("SHOOT")
    app.frame()
    assert isinstance(app.scene, MainMenuScene)

    # 17. Another match; leave it through the pause menu.
    start_match(app)
    second_match = app.scene.match
    win_round(app, 2)
    app.run_until(lambda: app.state() is BattleStateId.BATTLE)
    app.tap("PAUSE", player_id=2)
    app.frame()
    app.navigate(-1, player_id=2)
    app.navigate(-1, player_id=2)  # Resume -> Restart -> Main Menu
    app.tap("SHOOT", player_id=2)
    app.frame()
    assert isinstance(app.scene, MainMenuScene)
    assert [app.input.player(player).listener_count for player in (1, 2)] == [1, 1]  # the menu's only
    assert not app.mixer.effects_paused

    # 18. A completely new match: nothing from the old ones remains.
    start_match(app)
    app.frame()  # the match creates round 1...
    app.frame()  # ...which prepares the world and starts counting down
    assert app.scene.match is not second_match
    assert dict(app.scene.match.scores) == {1: 0, 2: 0} and app.scene.match.completed_rounds == 0
    assert app.state() is BattleStateId.COUNTDOWN
    assert app.scene.match.current_round.time_left_in_phase == pytest.approx(START_COUNTDOWN, abs=2 * FRAME)


def test_exit_from_the_main_menu_ends_the_application_and_shutdown_cleans_up():
    app = App()
    app.frame()

    app.navigate(-1)
    app.navigate(-1)
    app.tap("SHOOT")
    app.scenes.shutdown()

    assert not app.lifetime.is_running
    assert [app.input.player(player).listener_count for player in (1, 2)] == [0, 0]


def test_exit_from_the_pause_menu_ends_the_application_and_shutdown_cleans_up_the_battle():
    app = App()
    app.frame()
    start_match(app)
    app.run_until(lambda: app.state() is BattleStateId.BATTLE)
    app.tap("PAUSE")
    app.frame()
    for _ in range(3):
        app.navigate(-1)

    app.tap("SHOOT")
    app.scenes.shutdown()

    assert not app.lifetime.is_running
    assert [app.input.player(player).listener_count for player in (1, 2)] == [0, 0]
    assert app.mixer.active_loops == 0 and not app.mixer.effects_paused
