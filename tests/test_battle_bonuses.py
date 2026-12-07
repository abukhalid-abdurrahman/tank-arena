"""Bonuses inside the Battle scene: spawning around tanks, collection, shield vs shells, round lifecycle."""

import dataclasses
import random

from pygame.math import Vector2

from arena_fixtures import OPEN_LEVEL
from audio_fakes import make_mixer
from bonuses.bonus import Bonus
from bonuses.bonus_effects import BonusEffects
from bonuses.bonus_type import BonusType
from combat_fakes import FakeResources
from components.animation_component import AnimationComponent
from components.collider_component import ColliderComponent
from components.health_component import HealthComponent
from components.status_effects_component import StatusEffectsComponent
from components.tank_movement_component import TankMovementComponent
from input_fakes import FakeInputSystem
from input_system.actions import InputAction
from physics.collision_detection import detect_polygon_collision
from resources.asset_catalog import SoundId
from rounds.round_lifecycle import RoundPhase
from scenes.battle_scene import BattleScene
from scenes.scene_id import SceneId
from scenes.scene_manager import SceneManager
from settings import BattleSettings, BonusSettings, RoundSettings, ShieldBonusSettings, TankSettings
from status.status_effect import Stat, StatusEffectId

SCREEN_SIZE = (1280, 720)
FRAME = 1 / 60
SHELL_DAMAGE = TankSettings().weapon.projectile.damage
QUICK_BONUSES = BonusSettings(initial_delay=0.5, spawn_interval=0.5, respawn_delay=0.5, lifetime=30.0)


class Battle:
    def __init__(self, bonuses=QUICK_BONUSES, max_health=None, seed=5, enter=True):
        tank = BattleSettings().tank
        if max_health is not None:
            tank = dataclasses.replace(tank, max_health=max_health)
        self.settings = BattleSettings(
            tank=tank, bonuses=bonuses, rounds=RoundSettings(ending_duration=0.5, result_duration=0.5)
        )
        self.input = FakeInputSystem()
        self.mixer, self.backend = make_mixer()

        def make_scene():
            return BattleScene(
                FakeResources(), self.settings, self.input, SCREEN_SIZE, self.mixer, OPEN_LEVEL, rng=random.Random(seed)
            )

        self.make_scene = make_scene
        self.scene = make_scene()
        if enter:
            self.scene.on_enter()

    def tank(self, player_id):
        return next(tank for tank in self.scene.tanks if tank.player_id == player_id)

    def bonuses(self):
        return [obj for obj in self.scene.game_objects if isinstance(obj, Bonus) and not obj.is_destroyed]

    def run(self, seconds):
        for _ in range(round(seconds / FRAME)):
            self.scene.update(FRAME)

    def run_until(self, condition, limit_seconds=20.0):
        for _ in range(round(limit_seconds / FRAME)):
            if condition():
                return
            self.scene.update(FRAME)
        raise AssertionError("condition not reached in time")

    def sounds_played(self, sound_id):
        return sum(1 for channel in self.backend.channels if channel.sound is sound_id)


def polygon(game_object):
    return game_object.get_component(ColliderComponent).world_polygon()


def test_spawned_bonuses_never_overlap_tanks_or_each_other_and_stay_in_the_arena():
    crowded = dataclasses.replace(QUICK_BONUSES, spawn_interval=0.1, max_active=16)
    battle = Battle(crowded)

    battle.run(5.0)

    bonuses, tanks = battle.bonuses(), battle.scene.tanks
    assert len(bonuses) == 16
    for index, bonus in enumerate(bonuses):
        corners = polygon(bonus)
        assert all(0 <= corner.x <= SCREEN_SIZE[0] and 0 <= corner.y <= SCREEN_SIZE[1] for corner in corners)
        assert all(detect_polygon_collision(corners, polygon(tank)) is None for tank in tanks)
        assert all(detect_polygon_collision(corners, polygon(other)) is None for other in bonuses[index + 1:])
        assert bonus in battle.scene.physics.objects


def test_driving_over_a_bonus_collects_it_with_sound_and_sparkle():
    battle = Battle(dataclasses.replace(QUICK_BONUSES, pool=(BonusType.SPEED,), max_active=1))
    battle.run_until(lambda: battle.bonuses())
    (bonus,) = battle.bonuses()
    driver = battle.tank(1)  # faces right; park it just left of the bonus and drive forward
    driver.transform.position = bonus.transform.position - Vector2(80, 0)
    battle.input.player(1).apply({InputAction.MOVE: 1.0})

    battle.run_until(lambda: bonus.is_destroyed, limit_seconds=3.0)

    assert driver.get_component(TankMovementComponent).speed_multiplier == QUICK_BONUSES.speed.multiplier
    assert bonus not in battle.scene.physics.objects
    assert battle.sounds_played(SoundId.BONUS_PICKUP) == 1
    sparkles = [obj for obj in battle.scene.game_objects if obj.has_component(AnimationComponent)]
    assert any(sparkle.transform.position == bonus.transform.position for sparkle in sparkles)


def test_a_shielded_tank_takes_no_damage_and_shells_still_stop_on_it():
    battle = Battle(dataclasses.replace(QUICK_BONUSES, enabled=False, shield=ShieldBonusSettings(duration=2.0)))
    target = battle.tank(2)
    health = target.get_component(HealthComponent)
    BonusEffects(battle.settings.bonuses).apply(BonusType.SHIELD, target)

    battle.input.player(1).apply({InputAction.SHOOT: 1.0})
    battle.scene.update(FRAME)
    battle.input.player(1).apply({InputAction.SHOOT: 0.0})
    battle.run(1.9)

    assert health.current == health.maximum
    assert battle.sounds_played(SoundId.PROJECTILE_IMPACT) == 1  # deflected, like hitting a wall
    assert battle.sounds_played(SoundId.PLAYER_DAMAGE) == 0

    battle.input.player(1).apply({InputAction.SHOOT: 1.0})
    battle.scene.update(FRAME)
    battle.input.player(1).apply({InputAction.SHOOT: 0.0})
    battle.run(2.0)

    assert health.current == health.maximum - SHELL_DAMAGE


def test_when_the_round_is_decided_bonuses_and_effects_end_and_nothing_new_spawns():
    battle = Battle(max_health=SHELL_DAMAGE)
    battle.run_until(lambda: battle.bonuses())
    survivor = battle.tank(1)
    effects = BonusEffects(battle.settings.bonuses)
    effects.apply(BonusType.SPEED, survivor)
    effects.apply(BonusType.SHIELD, survivor)

    battle.input.player(1).apply({InputAction.SHOOT: 1.0})
    battle.scene.update(FRAME)
    battle.input.player(1).apply({InputAction.SHOOT: 0.0})
    battle.run_until(lambda: battle.scene.round.phase is not RoundPhase.FIGHTING)

    assert battle.bonuses() == []
    status = survivor.get_component(StatusEffectsComponent)
    assert [status.multiplier(stat) for stat in Stat] == [1.0, 1.0]
    battle.run(0.9)  # ending + most of the result: the spawner stays quiet
    assert battle.bonuses() == []


def test_every_round_starts_without_bonuses_or_effects_and_with_a_fresh_schedule():
    battle = Battle(max_health=SHELL_DAMAGE, enter=False)
    manager = SceneManager({SceneId.BATTLE: battle.make_scene}, initial_scene=battle.scene)

    for _ in range(2):
        scene = manager.current_scene
        battle.scene = scene
        assert battle.bonuses() == []
        assert scene.bonus_spawner.time_until_spawn == QUICK_BONUSES.initial_delay
        for tank in scene.tanks:
            assert not tank.get_component(StatusEffectsComponent).is_active(StatusEffectId.SPEED_BOOST)
            assert tank.get_component(TankMovementComponent).speed_multiplier == 1.0

        battle.run_until(lambda: battle.bonuses())
        BonusEffects(battle.settings.bonuses).apply(BonusType.SPEED, battle.tank(1))
        battle.input.player(1).apply({InputAction.SHOOT: 1.0})
        manager.update(FRAME)
        battle.input.player(1).apply({InputAction.SHOOT: 0.0})
        while manager.current_scene is scene:
            manager.update(FRAME)
