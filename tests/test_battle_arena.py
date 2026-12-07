"""The arena inside the Battle scene: shipped level, shells vs scenery, bonuses, round restarts."""

import dataclasses
import random

import pytest

from arena.arena import LevelError
from arena.level_definition import SpawnPoint, load_level
from arena.obstacles import Obstacle
from arena.walls import Wall, WallSegment
from arena_fixtures import COLUMNS, ROWS, make_level
from audio_fakes import make_mixer
from bonuses.bonus import Bonus
from combat_fakes import FakeResources
from components.collider_component import ColliderComponent
from components.health_component import HealthComponent
from input_fakes import FakeInputSystem
from input_system.actions import InputAction
from paths import LEVELS_DIR
from physics.collision_layers import CollisionLayer
from physics.narrow_phase import detect_collision
from resources.asset_catalog import SoundId
from scenes.battle_scene import BattleScene
from scenes.scene_id import SceneId
from scenes.scene_manager import SceneManager
from settings import BattleSettings, BonusSettings, RoundSettings

SCREEN_SIZE = (1280, 720)
FRAME = 1 / 60
SETTINGS = BattleSettings()
SHIPPED_LEVEL = load_level(LEVELS_DIR / SETTINGS.arena.level, [1, 2])

EMPTY_ROW = "." * COLUMNS


def shooting_range(target_symbol):
    """Player 1 at (160, 360) facing right, one target cell straight ahead at x=420."""
    rows = [EMPTY_ROW] * ROWS
    rows[9] = EMPTY_ROW[:10] + target_symbol + EMPTY_ROW[11:]
    return make_level(rows, spawns=(SpawnPoint(1, 4, 9.5, 90), SpawnPoint(2, 28, 2, 270)))


class Battle:
    def __init__(self, level=SHIPPED_LEVEL, settings=SETTINGS, enter=True):
        self.input = FakeInputSystem()
        self.mixer, self.backend = make_mixer()
        self.make_scene = lambda: BattleScene(
            FakeResources(), settings, self.input, SCREEN_SIZE, self.mixer, level, rng=random.Random(4)
        )
        self.scene = self.make_scene()
        if enter:
            self.scene.on_enter()

    def objects_of(self, kind):
        return [game_object for game_object in self.scene.game_objects if isinstance(game_object, kind)]

    def live(self, kind):
        return [game_object for game_object in self.objects_of(kind) if not game_object.is_destroyed]

    def shoot(self, player_id=1, settle_seconds=1.0):
        self.input.player(player_id).apply({InputAction.SHOOT: 1.0})
        self.scene.update(FRAME)
        self.input.player(player_id).apply({InputAction.SHOOT: 0.0})
        for _ in range(round(settle_seconds / FRAME)):
            self.scene.update(FRAME)

    def sounds_played(self, sound_id):
        return sum(1 for channel in self.backend.channels if channel.sound is sound_id)


def placed(game_object):
    return game_object.get_component(ColliderComponent).placed_shape()


def test_tanks_start_at_the_levels_spawn_points_inside_the_arena():
    battle = Battle()

    for tank in battle.scene.tanks:
        spawn = SHIPPED_LEVEL.spawn_for(tank.player_id)
        assert tank.transform.position == SHIPPED_LEVEL.spawn_position(spawn)
        assert tank.transform.rotation == spawn.direction_degrees


def test_every_wall_and_obstacle_is_in_physics_and_no_tank_starts_inside_one():
    battle = Battle()
    scenery = battle.objects_of(Wall) + battle.objects_of(Obstacle)

    assert len(battle.objects_of(Obstacle)) == len(SHIPPED_LEVEL.obstacles)
    assert all(item in battle.scene.physics.objects for item in scenery)
    assert not any(detect_collision(placed(tank), placed(item)) for tank in battle.scene.tanks for item in scenery)


def test_wall_segments_are_drawn_but_not_simulated():
    battle = Battle()

    segments = battle.objects_of(WallSegment)
    assert segments and not any(segment in battle.scene.physics.objects for segment in segments)


def test_a_shell_stops_at_a_wall_without_damage_and_with_an_impact_sound():
    battle = Battle(shooting_range("#"))

    battle.shoot()

    assert battle.live(Wall)  # walls are indestructible
    assert battle.sounds_played(SoundId.PROJECTILE_IMPACT) == 1
    assert battle.sounds_played(SoundId.PLAYER_DAMAGE) == 0


def test_shells_break_a_crate_after_enough_hits_and_its_cell_becomes_free():
    battle = Battle(shooting_range("c"))
    (crate,) = battle.live(Obstacle)
    hits_needed = round(SETTINGS.arena.crate.max_health / SETTINGS.tank.weapon.projectile.damage)

    for _ in range(hits_needed - 1):
        battle.shoot()
    assert not crate.is_destroyed and crate.get_component(HealthComponent).current > 0

    battle.shoot()

    assert crate.is_destroyed and crate not in battle.scene.physics.objects
    assert battle.sounds_played(SoundId.EXPLOSION) == 1
    # Its cell is open again: tanks can drive through and bonuses can appear there.
    assert battle.scene.physics.overlapping(placed(crate).shape, crate.transform.position, CollisionLayer.OBSTACLE) == ()


def test_a_rock_pile_takes_every_shell_and_stays():
    battle = Battle(shooting_range("r"))
    (rocks,) = battle.live(Obstacle)

    for _ in range(3):
        battle.shoot()

    assert not rocks.is_destroyed
    assert battle.sounds_played(SoundId.PROJECTILE_IMPACT) == 3


def test_a_tank_driving_at_a_wall_stops_in_front_of_it():
    battle = Battle(shooting_range("#"))
    tank = next(tank for tank in battle.scene.tanks if tank.player_id == 1)
    battle.input.player(1).apply({InputAction.MOVE: 1.0})

    for _ in range(round(3.0 / FRAME)):
        battle.scene.update(FRAME)

    # The wall cell starts at x=400; the hull's front (half its height, plus the offset) stops there.
    hull = tank.get_component(ColliderComponent).world_bounds()
    assert hull.right == pytest.approx(400, abs=1.0)


def test_bonuses_never_appear_on_walls_or_obstacles():
    crowded = dataclasses.replace(SETTINGS.bonuses, initial_delay=0.0, spawn_interval=0.05, max_active=16)
    battle = Battle(settings=dataclasses.replace(SETTINGS, bonuses=crowded))

    for _ in range(round(3.0 / FRAME)):
        battle.scene.update(FRAME)

    bonuses = battle.live(Bonus)
    scenery = battle.live(Wall) + battle.live(Obstacle)
    assert len(bonuses) == 16
    assert not any(detect_collision(placed(bonus), placed(item)) for bonus in bonuses for item in scenery)


def test_a_new_round_rebuilds_the_arena_once_with_crates_restored_and_nothing_duplicated():
    one_hit = dataclasses.replace(SETTINGS.tank, max_health=SETTINGS.tank.weapon.projectile.damage)
    settings = dataclasses.replace(
        SETTINGS, tank=one_hit, bonuses=BonusSettings(enabled=False), rounds=RoundSettings(0.2, 0.2)
    )
    battle = Battle(level=shooting_range("c"), settings=settings, enter=False)
    manager = SceneManager({SceneId.BATTLE: battle.make_scene}, initial_scene=battle.scene)
    first_round = manager.current_scene
    battle.scene = first_round
    old_scenery = battle.objects_of(Wall) + battle.objects_of(Obstacle)
    (crate,) = battle.live(Obstacle)
    crate.get_component(HealthComponent).take_damage(SETTINGS.arena.crate.max_health)
    battle.scene.tanks[1].get_component(HealthComponent).take_damage(one_hit.max_health)  # decides the round

    while manager.current_scene is first_round:
        manager.update(FRAME)

    battle.scene = manager.current_scene
    assert all(item.is_destroyed for item in old_scenery)
    assert len(battle.live(Obstacle)) == 1  # the crate is back, once
    assert len(battle.scene.physics.objects) == len(battle.live(Obstacle)) + len(battle.live(Wall)) + 2


def test_a_level_whose_spawn_point_has_no_room_for_a_tank_fails_clearly():
    rows = [EMPTY_ROW] * ROWS
    rows[8] = EMPTY_ROW[:4] + "#" + EMPTY_ROW[5:]  # right above player 1's spawn
    level = make_level(rows, spawns=(SpawnPoint(1, 4.5, 9.5, 90), SpawnPoint(2, 28, 9, 270)))

    with pytest.raises(LevelError, match="player 1 .* blocked by Wall"):
        Battle(level)
