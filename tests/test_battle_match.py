"""A whole match in the Battle scene, with real shells: start delay, five rounds, the result, and then nothing."""

import dataclasses

import pygame

from battle_fixtures import SCREEN_SIZE, Battle, quick_battle_settings
from resources.asset_catalog import SoundId
from rounds.match_manager import MatchPhase
from rounds.round_lifecycle import RoundPhase
from scenes.battle_states import BattleStateId
from settings import MatchSettings, TankSettings

ONE_HIT = dataclasses.replace(TankSettings(), max_health=TankSettings().weapon.projectile.damage)
BOTH = (1, 2)


def play_round(battle, *shooters):
    """Both tanks face each other: each shooter's single shell destroys the other tank (both: a draw)."""
    battle.run_until_fighting()
    battle.fire(*shooters)
    battle.run_until(lambda: battle.round.phase is RoundPhase.FINISHED)


def test_the_match_countdown_keeps_tanks_in_place_and_locked():
    settings = quick_battle_settings(match=MatchSettings(start_countdown=1.0))
    battle = Battle(settings, fight=False)
    starts = [tank.transform.position.copy() for tank in battle.battlefield.tanks]
    battle.press(1, MOVE=1.0, SHOOT=1.0)

    battle.run(0.9)

    assert battle.state is BattleStateId.COUNTDOWN and battle.round.phase is RoundPhase.COUNTDOWN
    assert [tank.transform.position for tank in battle.battlefield.tanks] == starts
    assert battle.projectiles() == [] and battle.sounds_played(SoundId.TANK_SHOOTING) == 0


def test_a_full_match_is_five_rounds_scored_by_their_winners():
    battle = Battle(quick_battle_settings(tank=ONE_HIT), fight=False)

    for shooters in ((1,), (2,), BOTH, (1,), (1,)):
        play_round(battle, *shooters)

    match = battle.match
    assert match.phase is MatchPhase.FINISHED
    assert match.completed_rounds == 5 and match.current_round.number == 5
    assert dict(match.scores) == {1: 3, 2: 1}
    assert match.result.winner == 1


def test_a_match_with_equal_points_is_a_draw():
    battle = Battle(quick_battle_settings(tank=ONE_HIT), fight=False)

    for shooters in ((1,), (2,), BOTH, BOTH, BOTH):
        play_round(battle, *shooters)

    assert battle.match.result.is_draw and dict(battle.match.scores) == {1: 1, 2: 1}


def test_after_the_match_nothing_restarts_and_nobody_can_fight():
    battle = Battle(quick_battle_settings(tank=ONE_HIT, match=MatchSettings(total_rounds=1, start_countdown=0.0)), fight=False)
    play_round(battle, 1)
    (survivor,) = battle.battlefield.tanks
    battle.press(1, MOVE=1.0, ROTATE=1.0, SHOOT=1.0)
    battle.run(1.0)  # let the survivor coast to a stop
    resting = survivor.transform.position.copy()

    battle.run(10.0)

    assert battle.match.phase is MatchPhase.FINISHED and battle.match.current_round.number == 1
    assert battle.battlefield.tanks == (survivor,) and survivor.transform.position == resting
    assert battle.projectiles() == [] and battle.battlefield.bonus_spawner is None
    assert battle.match.is_combat_active is False


def test_the_last_rounds_result_is_shown_without_a_next_round_countdown():
    battle = Battle(quick_battle_settings(tank=ONE_HIT, match=MatchSettings(total_rounds=1, start_countdown=0.0)), fight=False)
    play_round(battle, 2)
    screen = pygame.Surface(SCREEN_SIZE)

    battle.scene.render(screen)

    assert battle.match.time_until_next_round is None
    assert screen.get_at(screen.get_rect().center)[:3] != (0, 0, 0)  # the result banner is still up
