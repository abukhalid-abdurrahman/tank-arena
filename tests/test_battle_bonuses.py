"""Bonuses inside the Battle scene: spawning around tanks, collection, shield vs shells, round lifecycle."""

import dataclasses

from pygame.math import Vector2

import battle_fixtures
from battle_fixtures import SCREEN_SIZE, quick_battle_settings
from bonuses.bonus import Bonus
from bonuses.bonus_effects import BonusEffects
from bonuses.bonus_type import BonusType
from components.animation_component import AnimationComponent
from components.collider_component import ColliderComponent
from components.health_component import HealthComponent
from components.status_effects_component import StatusEffectsComponent
from components.tank_movement_component import TankMovementComponent
from input_system.actions import InputAction
from physics.collision_detection import detect_polygon_collision
from resources.asset_catalog import SoundId
from rounds.round_lifecycle import RoundPhase
from settings import BonusSettings, ShieldBonusSettings, TankSettings
from status.status_effect import Stat, StatusEffectId

SHELL_DAMAGE = TankSettings().weapon.projectile.damage
QUICK_BONUSES = BonusSettings(initial_delay=0.5, spawn_interval=0.5, respawn_delay=0.5, lifetime=30.0)


class Battle(battle_fixtures.Battle):
    def __init__(self, bonuses=QUICK_BONUSES, max_health=None, seed=5):
        tank = TankSettings()
        if max_health is not None:
            tank = dataclasses.replace(tank, max_health=max_health)
        super().__init__(quick_battle_settings(tank=tank, bonuses=bonuses), seed=seed)

    def bonuses(self):
        return self.live(Bonus)


def polygon(game_object):
    return game_object.get_component(ColliderComponent).world_polygon()


def test_spawned_bonuses_never_overlap_tanks_or_each_other_and_stay_in_the_arena():
    crowded = dataclasses.replace(QUICK_BONUSES, spawn_interval=0.1, max_active=16)
    battle = Battle(crowded)

    battle.run(5.0)

    bonuses, tanks = battle.bonuses(), battle.battlefield.tanks
    assert len(bonuses) == 16
    for index, bonus in enumerate(bonuses):
        corners = polygon(bonus)
        assert all(0 <= corner.x <= SCREEN_SIZE[0] and 0 <= corner.y <= SCREEN_SIZE[1] for corner in corners)
        assert all(detect_polygon_collision(corners, polygon(tank)) is None for tank in tanks)
        assert all(detect_polygon_collision(corners, polygon(other)) is None for other in bonuses[index + 1:])
        assert bonus in battle.battlefield.physics.objects


def test_driving_over_a_bonus_collects_it_with_sound_and_sparkle():
    battle = Battle(dataclasses.replace(QUICK_BONUSES, pool=(BonusType.SPEED,), max_active=1))
    battle.run_until(lambda: battle.bonuses())
    (bonus,) = battle.bonuses()
    driver = battle.tank(1)  # faces right; park it just left of the bonus and drive forward
    driver.transform.position = bonus.transform.position - Vector2(80, 0)
    battle.input.player(1).apply({InputAction.MOVE: 1.0})

    battle.run_until(lambda: bonus.is_destroyed, limit_seconds=3.0)

    assert driver.get_component(TankMovementComponent).speed_multiplier == QUICK_BONUSES.speed.multiplier
    assert bonus not in battle.battlefield.physics.objects
    assert battle.sounds_played(SoundId.BONUS_PICKUP) == 1
    sparkles = [obj for obj in battle.battlefield.game_objects if obj.has_component(AnimationComponent)]
    assert any(sparkle.transform.position == bonus.transform.position for sparkle in sparkles)


def test_a_shielded_tank_takes_no_damage_and_shells_still_stop_on_it():
    battle = Battle(dataclasses.replace(QUICK_BONUSES, enabled=False, shield=ShieldBonusSettings(duration=2.0)))
    target = battle.tank(2)
    health = target.get_component(HealthComponent)
    BonusEffects(battle.settings.bonuses).apply(BonusType.SHIELD, target)

    battle.input.player(1).apply({InputAction.SHOOT: 1.0})
    battle.update()
    battle.input.player(1).apply({InputAction.SHOOT: 0.0})
    battle.run(1.9)

    assert health.current == health.maximum
    assert battle.sounds_played(SoundId.PROJECTILE_IMPACT) == 1  # deflected, like hitting a wall
    assert battle.sounds_played(SoundId.PLAYER_DAMAGE) == 0

    battle.input.player(1).apply({InputAction.SHOOT: 1.0})
    battle.update()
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
    battle.update()
    battle.input.player(1).apply({InputAction.SHOOT: 0.0})
    battle.run_until(lambda: battle.round.phase is not RoundPhase.PLAYING)

    assert battle.bonuses() == []
    status = survivor.get_component(StatusEffectsComponent)
    assert [status.multiplier(stat) for stat in Stat] == [1.0, 1.0]
    battle.run(0.9)  # ending + most of the result: the spawner stays quiet
    assert battle.bonuses() == []


def test_every_round_starts_without_bonuses_or_effects_and_with_a_fresh_schedule():
    battle = Battle(max_health=SHELL_DAMAGE)

    for _ in range(2):
        assert battle.bonuses() == []
        assert battle.battlefield.bonus_spawner.time_until_spawn == QUICK_BONUSES.initial_delay
        for tank in battle.battlefield.tanks:
            assert not tank.get_component(StatusEffectsComponent).is_active(StatusEffectId.SPEED_BOOST)
            assert tank.get_component(TankMovementComponent).speed_multiplier == 1.0

        battle.run_until(lambda: battle.bonuses())
        BonusEffects(battle.settings.bonuses).apply(BonusType.SPEED, battle.tank(1))
        finished = battle.round
        battle.fire(1)
        battle.run_until(lambda: battle.round is not finished)
        battle.run_until_fighting()


def test_no_bonus_appears_before_the_fight_starts():
    settings = quick_battle_settings(bonuses=dataclasses.replace(QUICK_BONUSES, initial_delay=0.0))
    waiting = battle_fixtures.Battle(
        dataclasses.replace(
            settings,
            match=dataclasses.replace(settings.match, start_delay=2.0),
            rounds=dataclasses.replace(settings.rounds, countdown_duration=2.0),
        ),
        fight=False,
    )

    waiting.run(3.5)  # the whole start delay and most of the countdown

    assert waiting.battlefield.bonus_spawner is None and waiting.live(Bonus) == []
