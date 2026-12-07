"""The whole round in the Battle scene: hit -> destruction -> winner -> result -> next round.

Tanks get exactly one shell's worth of health, so a single hit decides a
round and the tests stay short. Everything runs headless with fake assets
and a fake mixer, frame by frame through ``BattleScene.update``.
"""

import dataclasses
from functools import partial

import pygame
import pytest

from audio_fakes import make_mixer
from combat_fakes import FakeResources
from components.ammunition_component import AmmunitionComponent
from components.health_component import HealthComponent
from components.weapon_component import WeaponComponent
from game_objects.projectile import Projectile
from input_fakes import FakeInputSystem
from input_system.actions import InputAction
from resources.asset_catalog import SoundId
from rounds.round_lifecycle import RoundPhase
from rounds.round_referee import RoundOutcome
from arena_fixtures import OPEN_LEVEL
from scenes.battle_scene import BattleScene
from scenes.scene_id import SceneId
from scenes.scene_manager import SceneManager
from settings import BattleSettings, RoundSettings, TankSettings

SCREEN_SIZE = (1280, 720)
FRAME = 1 / 60
SHELL_DAMAGE = TankSettings().weapon.projectile.damage
ROUNDS = RoundSettings(ending_duration=0.5, result_duration=1.0)
ONE_HIT_BATTLE = BattleSettings(
    tank=dataclasses.replace(BattleSettings().tank, max_health=SHELL_DAMAGE),
    rounds=ROUNDS,
)
ENGINE_LOOPS_PER_TANK = 2  # engine + tracks


class Battle:
    """A BattleScene with its fake input and mixer, plus helpers to play it."""

    def __init__(self, settings=ONE_HIT_BATTLE, enter=True):
        self.input = FakeInputSystem()
        self.mixer, self.backend = make_mixer()
        self.make_scene = partial(
            BattleScene, FakeResources(), settings, self.input, SCREEN_SIZE, self.mixer, OPEN_LEVEL
        )
        self.scene = self.make_scene()
        if enter:
            self.scene.on_enter()

    def tank(self, player_id):
        return next(tank for tank in self.scene.tanks if tank.player_id == player_id)

    def fire(self, *player_ids):
        """Tap Shoot for one frame: exactly one shell per player."""
        for player_id in player_ids:
            self.input.player(player_id).apply({InputAction.SHOOT: 1.0})
        self.scene.update(FRAME)
        for player_id in player_ids:
            self.input.player(player_id).apply({InputAction.SHOOT: 0.0})

    def run_until(self, condition, limit_seconds=10.0):
        for _ in range(round(limit_seconds / FRAME)):
            if condition():
                return
            self.scene.update(FRAME)
        raise AssertionError("condition not reached in time")

    def play_until_decided(self):
        self.run_until(lambda: self.scene.round.phase is not RoundPhase.FIGHTING)

    def sounds_played(self, sound_id):
        return sum(1 for channel in self.backend.channels if channel.sound is sound_id)

    def projectiles(self):
        # A destroyed shell is dropped from the scene at the end of the next update.
        return [
            game_object
            for game_object in self.scene.game_objects
            if isinstance(game_object, Projectile) and not game_object.is_destroyed
        ]


@pytest.mark.parametrize(("shooter", "victim"), [(1, 2), (2, 1)], ids=["player 1 wins", "player 2 wins"])
def test_the_surviving_player_wins(shooter, victim):
    battle = Battle()
    victim_tank = battle.tank(victim)

    battle.fire(shooter)
    battle.play_until_decided()

    assert battle.scene.round.outcome == RoundOutcome(winner=shooter)
    assert victim_tank.is_destroyed
    assert [tank.player_id for tank in battle.scene.tanks] == [shooter]


def test_tanks_destroyed_in_the_same_frame_is_a_draw():
    # Mirror-image spawns: both shells fly the same distance and land in the same physics step.
    battle = Battle()

    battle.fire(1, 2)
    battle.play_until_decided()

    assert battle.scene.round.outcome == RoundOutcome(winner=None)
    assert battle.scene.tanks == ()


def test_destruction_explodes_and_sounds_exactly_once():
    battle = Battle()

    battle.fire(1)
    battle.play_until_decided()
    battle.run_until(lambda: battle.scene.round.phase is RoundPhase.FINISHED)

    assert battle.sounds_played(SoundId.EXPLOSION) == 1
    assert battle.sounds_played(SoundId.VICTORY) == 1
    assert battle.sounds_played(SoundId.DEFEAT) == 0


def test_a_draw_is_announced_with_the_draw_sound():
    battle = Battle()

    battle.fire(1, 2)
    battle.run_until(lambda: battle.scene.round.phase is RoundPhase.FINISHED)

    assert (battle.sounds_played(SoundId.DEFEAT), battle.sounds_played(SoundId.VICTORY)) == (1, 0)


def test_destroyed_tank_stops_moving_shooting_colliding_and_sounding():
    battle = Battle()
    victim = battle.tank(2)
    battle.input.player(2).apply({InputAction.MOVE: 1.0, InputAction.SHOOT: 1.0})

    battle.fire(1)
    battle.run_until(lambda: victim.is_destroyed)
    wreck_position = victim.transform.position.copy()
    shells_before = len(battle.projectiles())
    for _ in range(30):
        battle.scene.update(FRAME)

    assert victim.transform.position == wreck_position
    assert victim not in battle.scene.physics.objects
    assert all(shell.owner is not victim for shell in battle.projectiles()[shells_before:])
    assert battle.mixer.active_loops == ENGINE_LOOPS_PER_TANK  # only the survivor's engine and tracks


def test_once_decided_nobody_can_shoot_or_be_hurt():
    battle = Battle()
    survivor = battle.tank(1)
    battle.fire(1)
    battle.play_until_decided()

    # Player 2's last shell (fired at the same moment) would also be removed;
    # here player 1 simply keeps holding Shoot after winning.
    battle.input.player(1).apply({InputAction.SHOOT: 1.0, InputAction.MOVE: 1.0})
    for _ in range(30):
        battle.scene.update(FRAME)

    assert battle.projectiles() == []
    assert survivor.get_component(HealthComponent).current == SHELL_DAMAGE
    assert survivor.get_component(WeaponComponent).can_fire() is False


def test_shells_in_flight_are_removed_when_the_round_is_decided():
    battle = Battle(dataclasses.replace(ONE_HIT_BATTLE, tank=dataclasses.replace(ONE_HIT_BATTLE.tank, max_health=1)))
    battle.fire(1)
    # Player 2 fires a moment later: player 1's shell lands first, player 2's is still in the air.
    for _ in range(5):
        battle.scene.update(FRAME)
    battle.fire(2)

    battle.play_until_decided()

    assert battle.scene.round.outcome == RoundOutcome(winner=1)
    assert battle.projectiles() == []
    assert not battle.tank(1).is_destroyed


def test_the_result_is_shown_after_the_ending_and_the_next_round_is_requested():
    battle = Battle()
    battle.fire(1)
    battle.play_until_decided()
    screen = pygame.Surface(SCREEN_SIZE)

    battle.run_until(lambda: battle.scene.round.phase is RoundPhase.RESULT)
    battle.scene.render(screen)
    banner_center = screen.get_at(screen.get_rect().center)

    assert banner_center[:3] != (0, 0, 0)  # the (fake, blue) banner covers the middle of the arena
    next_scene = None
    while next_scene is None:
        next_scene = battle.scene.update(FRAME)
    assert next_scene is SceneId.BATTLE


def test_consecutive_rounds_each_start_clean():
    battle = Battle(enter=False)  # the SceneManager enters its initial scene itself
    manager = SceneManager({SceneId.BATTLE: battle.make_scene}, initial_scene=battle.scene)
    previous_tanks = ()

    for round_number in range(3):
        scene = manager.current_scene
        tanks = scene.tanks
        assert [tank.player_id for tank in tanks] == [1, 2]
        assert not any(tank in previous_tanks for tank in tanks)
        assert all(previous.is_destroyed for previous in previous_tanks)
        for tank in tanks:
            assert tank.get_component(HealthComponent).fraction == 1.0
            ammunition = tank.get_component(AmmunitionComponent)
            assert ammunition.count == ammunition.maximum
            assert tank.get_component(WeaponComponent).cooldown.is_ready
        assert scene.round.phase is RoundPhase.FIGHTING
        assert len(list(scene.game_objects)) == len(tanks)  # no leftover shells or effects
        assert set(scene.physics.objects) == set(tanks)

        winner = round_number % 2 + 1
        battle.input.player(winner).apply({InputAction.SHOOT: 1.0})
        manager.update(FRAME)
        battle.input.player(winner).apply({InputAction.SHOOT: 0.0})
        assert scene.round.outcome is None
        # Engines start on the first frame; the previous round's must all have stopped.
        assert battle.mixer.active_loops == len(tanks) * ENGINE_LOOPS_PER_TANK
        while manager.current_scene is scene:
            manager.update(FRAME)
        assert scene.round.outcome == RoundOutcome(winner=winner)
        previous_tanks = tanks
