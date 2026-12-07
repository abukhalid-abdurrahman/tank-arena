"""One round inside the Battle scene: countdown -> fight -> destruction -> result -> a clean next round.

Tanks get exactly one shell's worth of health, so a single hit decides a
round and the tests stay short. Everything runs headless with fake assets
and a fake mixer, frame by frame through ``BattleScene.update``.
"""

import dataclasses

import pygame
import pytest

from arena.walls import Wall, WallSegment
from arena_fixtures import make_level, COLUMNS, ROWS
from battle_fixtures import QUICK_ROUNDS, SCREEN_SIZE, Battle, quick_battle_settings
from components.ammunition_component import AmmunitionComponent
from components.health_component import HealthComponent
from components.rigid_body_component import RigidBodyComponent
from components.weapon_component import WeaponComponent
from resources.asset_catalog import SoundId
from rounds.round_lifecycle import RoundPhase
from rounds.round_referee import RoundOutcome
from settings import MatchSettings, TankSettings

SHELL_DAMAGE = TankSettings().weapon.projectile.damage
ONE_HIT = dataclasses.replace(TankSettings(), max_health=SHELL_DAMAGE)
ONE_HIT_BATTLE = quick_battle_settings(tank=ONE_HIT)
ENGINE_LOOPS_PER_TANK = 2  # engine + tracks


def with_countdown(seconds):
    """A real countdown; the start delay must be at least as long (a settings rule)."""
    return quick_battle_settings(
        match=MatchSettings(start_countdown=seconds), rounds=dataclasses.replace(QUICK_ROUNDS, countdown_duration=seconds)
    )


def play_until_decided(battle):
    battle.run_until(lambda: battle.round.phase is not RoundPhase.PLAYING)


# --- Before the fight -------------------------------------------------------------------


def test_during_the_countdown_tanks_wait_at_their_spawn_and_cannot_shoot():
    battle = Battle(with_countdown(1.0), fight=False)
    battle.run_until(lambda: battle.round is not None and battle.round.phase is RoundPhase.COUNTDOWN)
    starts = {tank.player_id: tank.transform.position.copy() for tank in battle.battlefield.tanks}
    battle.press(1, MOVE=1.0, ROTATE=1.0, SHOOT=1.0)
    battle.press(2, MOVE=1.0, SHOOT=1.0)

    battle.run(0.9)

    assert battle.round.phase is RoundPhase.COUNTDOWN
    assert {tank.player_id: tank.transform.position for tank in battle.battlefield.tanks} == starts
    assert battle.projectiles() == []
    assert battle.sounds_played(SoundId.TANK_SHOOTING) == 0


def test_when_the_countdown_ends_the_players_take_control():
    battle = Battle(with_countdown(1.0), fight=False)
    battle.press(1, MOVE=1.0)

    battle.run_until(lambda: battle.match.is_combat_active, limit_seconds=2.2)
    start = battle.tank(1).transform.position.copy()
    battle.run(0.5)

    assert battle.round.phase is RoundPhase.PLAYING
    assert battle.tank(1).transform.position != start


# --- Deciding the round -----------------------------------------------------------------


@pytest.mark.parametrize(("shooter", "victim"), [(1, 2), (2, 1)], ids=["player 1 wins", "player 2 wins"])
def test_the_surviving_player_wins_the_round_and_a_point(shooter, victim):
    battle = Battle(ONE_HIT_BATTLE)
    victim_tank = battle.tank(victim)

    battle.fire(shooter)
    play_until_decided(battle)

    assert battle.round.outcome == RoundOutcome(winner=shooter)
    assert victim_tank.is_destroyed
    assert [tank.player_id for tank in battle.battlefield.tanks] == [shooter]
    battle.run_until(lambda: battle.round.phase is RoundPhase.FINISHED)
    assert battle.match.scores == {shooter: 1, victim: 0}


def test_tanks_destroyed_in_the_same_frame_is_a_draw_worth_no_points():
    # Mirror-image spawns: both shells fly the same distance and land in the same physics step.
    battle = Battle(ONE_HIT_BATTLE)

    battle.fire(1, 2)
    battle.run_until(lambda: battle.round.phase is RoundPhase.FINISHED)

    assert battle.round.outcome == RoundOutcome(winner=None)
    assert battle.battlefield.tanks == ()
    assert battle.match.scores == {1: 0, 2: 0}


def test_destruction_explodes_and_the_result_sounds_exactly_once():
    battle = Battle(ONE_HIT_BATTLE)

    battle.fire(1)
    battle.run_until(lambda: battle.round.phase is RoundPhase.FINISHED)
    battle.run(0.5)

    assert battle.sounds_played(SoundId.EXPLOSION) == 1
    assert battle.sounds_played(SoundId.VICTORY) == 1
    assert battle.sounds_played(SoundId.DEFEAT) == 0


def test_a_draw_is_announced_with_the_draw_sound():
    battle = Battle(ONE_HIT_BATTLE)

    battle.fire(1, 2)
    battle.run_until(lambda: battle.round.phase is RoundPhase.FINISHED)

    assert (battle.sounds_played(SoundId.DEFEAT), battle.sounds_played(SoundId.VICTORY)) == (1, 0)


def test_destroyed_tank_stops_moving_shooting_colliding_and_sounding():
    battle = Battle(ONE_HIT_BATTLE)
    victim = battle.tank(2)
    battle.press(2, MOVE=1.0, SHOOT=1.0)

    battle.fire(1)
    battle.run_until(lambda: victim.is_destroyed)
    wreck_position = victim.transform.position.copy()
    for _ in range(30):
        battle.update()

    assert victim.transform.position == wreck_position
    assert victim not in battle.battlefield.physics.objects
    assert all(shell.owner is not victim for shell in battle.projectiles())
    assert battle.mixer.active_loops == ENGINE_LOOPS_PER_TANK  # only the survivor's engine and tracks


# --- After the decision -----------------------------------------------------------------


def test_once_decided_nobody_can_shoot_or_be_hurt():
    battle = Battle(ONE_HIT_BATTLE)
    survivor = battle.tank(1)
    battle.fire(1)
    play_until_decided(battle)

    battle.press(1, SHOOT=1.0, MOVE=1.0)
    for _ in range(30):
        battle.update()

    assert battle.projectiles() == []
    assert survivor.get_component(HealthComponent).current == SHELL_DAMAGE
    assert survivor.get_component(WeaponComponent).can_fire() is False
    assert battle.match.is_combat_active is False


def test_shells_in_flight_are_removed_when_the_round_is_decided():
    battle = Battle(quick_battle_settings(tank=dataclasses.replace(ONE_HIT, max_health=1)))
    battle.fire(1)
    # Player 2 fires a moment later: player 1's shell lands first, player 2's is still in the air.
    battle.run(5 / 60)
    battle.fire(2)

    play_until_decided(battle)

    assert battle.round.outcome == RoundOutcome(winner=1)
    assert battle.projectiles() == []
    assert not battle.tank(1).is_destroyed


def test_the_result_is_shown_with_a_countdown_to_the_next_round():
    battle = Battle(ONE_HIT_BATTLE)
    battle.fire(1)
    screen = pygame.Surface(SCREEN_SIZE)

    battle.run_until(lambda: battle.round.phase is RoundPhase.FINISHED)
    battle.scene.render(screen)

    assert screen.get_at(screen.get_rect().center)[:3] != (0, 0, 0)  # the (fake, blue) banner covers the middle
    assert battle.match.time_until_next_round == pytest.approx(QUICK_ROUNDS.result_duration)


# --- The next round ---------------------------------------------------------------------


def next_round(battle):
    finished = battle.round
    battle.run_until(lambda: battle.round is not finished)
    battle.run_until_fighting()


def test_a_new_round_restores_spawn_poses_health_motion_ammunition_and_cooldown():
    battle = Battle()
    spawns = {tank.player_id: (tank.transform.position.copy(), tank.transform.rotation) for tank in battle.battlefield.tanks}
    survivor, loser = battle.tank(1), battle.tank(2)
    battle.press(1, MOVE=1.0, ROTATE=1.0)
    battle.fire(1)  # uses a shell and starts the cooldown
    battle.run(0.5)
    survivor.get_component(HealthComponent).take_damage(10)
    loser.get_component(HealthComponent).take_damage(loser.get_component(HealthComponent).maximum)
    battle.press(1, MOVE=0.0, ROTATE=0.0)

    next_round(battle)

    for tank in battle.battlefield.tanks:
        position, rotation = spawns[tank.player_id]
        assert (tank.transform.position, tank.transform.rotation) == (position, rotation)
        assert tank.get_component(HealthComponent).fraction == 1.0
        body = tank.get_component(RigidBodyComponent)
        assert (body.velocity.length(), body.angular_velocity) == (0.0, 0.0)
        ammunition = tank.get_component(AmmunitionComponent)
        assert ammunition.count == ammunition.maximum
        assert tank.get_component(WeaponComponent).cooldown.is_ready


def test_a_new_round_starts_with_fresh_tanks_no_shells_and_only_the_engines_of_the_new_tanks():
    battle = Battle(ONE_HIT_BATTLE)
    old_tanks = battle.battlefield.tanks
    battle.fire(1)
    battle.press(2, SHOOT=1.0)  # keeps firing until destroyed
    battle.run_until(lambda: battle.round.phase is not RoundPhase.PLAYING)
    battle.press(2, SHOOT=0.0)

    next_round(battle)
    battle.update()  # engines start on a tank's first frame

    tanks = battle.battlefield.tanks
    assert [tank.player_id for tank in tanks] == [1, 2]
    assert all(old.is_destroyed for old in old_tanks) and not set(tanks) & set(old_tanks)
    assert battle.projectiles() == []
    assert battle.mixer.active_loops == len(tanks) * ENGINE_LOOPS_PER_TANK


def test_the_walls_are_built_once_and_kept_for_every_round():
    rows = ["." * COLUMNS] * ROWS
    rows[2] = "." * 10 + "####" + "." * (COLUMNS - 14)
    battle = Battle(ONE_HIT_BATTLE, level=make_level(rows))
    walls = battle.live(Wall) + battle.live(WallSegment)

    for _ in range(2):
        battle.fire(1)
        next_round(battle)

    assert battle.live(Wall) + battle.live(WallSegment) == walls
    assert all(wall in battle.battlefield.physics.objects for wall in battle.live(Wall))
