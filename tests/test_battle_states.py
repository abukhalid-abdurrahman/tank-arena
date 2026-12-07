"""The game flow inside the Battle scene: Countdown -> Battle -> Round End -> ... -> Match End, plus Pause."""

import dataclasses
import logging
from types import SimpleNamespace

import pygame
import pytest

from arena.obstacles import Obstacle
from arena.walls import Wall
from battle_fixtures import FRAME, QUICK_ROUNDS, SCREEN_SIZE, Battle, quick_battle_settings
from bonuses.bonus import Bonus
from components.health_component import HealthComponent
from resources.asset_catalog import MusicId
from rounds.match_manager import MatchPhase
from rounds.round_lifecycle import RoundPhase
from scenes.battle_states import BattleStateId, flow_state_for
from settings import BonusSettings, MatchSettings, TankSettings

ONE_HIT = dataclasses.replace(TankSettings(), max_health=TankSettings().weapon.projectile.damage)
START_COUNTDOWN, ROUND_COUNTDOWN = 2.0, 1.0


def with_countdowns(total_rounds=5, **overrides):
    return quick_battle_settings(
        tank=ONE_HIT,
        match=MatchSettings(total_rounds=total_rounds, start_countdown=START_COUNTDOWN),
        rounds=dataclasses.replace(QUICK_ROUNDS, countdown_duration=ROUND_COUNTDOWN),
        **overrides,
    )


def decide_round(battle, *shooters):
    """In BATTLE: each shooter's shell destroys the tank across the arena (both shooting: a draw)."""
    battle.fire(*shooters)
    battle.run_until(lambda: battle.state is not BattleStateId.BATTLE)


# --- Where the flow is, read from the match ------------------------------------------


def stub_match(match_phase, round_phase=None):
    current_round = None if round_phase is None else SimpleNamespace(phase=round_phase)
    return SimpleNamespace(phase=match_phase, current_round=current_round)


@pytest.mark.parametrize(
    "match_phase, round_phase, expected",
    [
        (MatchPhase.PREPARING, None, BattleStateId.COUNTDOWN),
        (MatchPhase.IN_PROGRESS, RoundPhase.PREPARING, BattleStateId.COUNTDOWN),
        (MatchPhase.IN_PROGRESS, RoundPhase.COUNTDOWN, BattleStateId.COUNTDOWN),
        (MatchPhase.IN_PROGRESS, RoundPhase.PLAYING, BattleStateId.BATTLE),
        (MatchPhase.IN_PROGRESS, RoundPhase.ENDING, BattleStateId.ROUND_END),
        (MatchPhase.IN_PROGRESS, RoundPhase.FINISHED, BattleStateId.ROUND_END),
        (MatchPhase.FINISHED, RoundPhase.FINISHED, BattleStateId.MATCH_END),
    ],
)
def test_the_flow_state_follows_the_match_and_its_round(match_phase, round_phase, expected):
    assert flow_state_for(stub_match(match_phase, round_phase)) is expected


# --- The whole flow -----------------------------------------------------------------


def test_a_new_battle_starts_in_the_countdown():
    battle = Battle(with_countdowns(), fight=False)

    assert battle.state is BattleStateId.COUNTDOWN
    assert battle.match.scores == {1: 0, 2: 0}


def test_a_match_flows_countdown_battle_round_end_and_ends_after_its_last_round():
    battle = Battle(with_countdowns(total_rounds=2), fight=False)
    states = [battle.state]

    while battle.state is not BattleStateId.MATCH_END:
        if battle.state is BattleStateId.BATTLE and battle.round.outcome is None:
            battle.fire(1)  # the shell decides the round a moment later
        else:
            battle.update()
        if battle.state is not states[-1]:
            states.append(battle.state)

    assert states == [
        BattleStateId.COUNTDOWN,
        BattleStateId.BATTLE,
        BattleStateId.ROUND_END,
        BattleStateId.COUNTDOWN,
        BattleStateId.BATTLE,
        BattleStateId.ROUND_END,
        BattleStateId.MATCH_END,
    ]


def seconds_until_battle(battle):
    frames = 0
    while battle.state is not BattleStateId.BATTLE:
        battle.update()
        frames += 1
    return frames * FRAME


def test_the_first_countdown_is_the_long_match_countdown_and_later_ones_the_short_round_countdown():
    battle = Battle(with_countdowns(), fight=False)

    first = seconds_until_battle(battle)
    decide_round(battle, 1)
    battle.run_until(lambda: battle.state is BattleStateId.COUNTDOWN)
    second = seconds_until_battle(battle)

    # Plus a couple of frames: creating and preparing the round.
    assert first == pytest.approx(START_COUNTDOWN, abs=3 * FRAME)
    assert second == pytest.approx(ROUND_COUNTDOWN, abs=3 * FRAME)


def test_the_countdown_is_shown_while_it_runs():
    battle = Battle(with_countdowns(), fight=False)
    battle.run(0.5)
    with_number, world_only = pygame.Surface(SCREEN_SIZE), pygame.Surface(SCREEN_SIZE)

    battle.scene.render(with_number)
    battle.battlefield.render(world_only)

    assert pygame.image.tobytes(with_number, "RGB") != pygame.image.tobytes(world_only, "RGB")


def test_after_the_match_the_final_result_stays_and_is_logged(caplog):
    battle = Battle(with_countdowns(total_rounds=1), fight=False)
    battle.run_until(lambda: battle.state is BattleStateId.BATTLE)

    with caplog.at_level(logging.INFO):
        decide_round(battle, 2)
        battle.run_until(lambda: battle.state is BattleStateId.MATCH_END)
    battle.run(10.0)

    assert battle.state is BattleStateId.MATCH_END and battle.match.current_round.number == 1
    assert "Match finished: player 2 wins (scores {1: 0, 2: 1})" in caplog.text


# --- Pause --------------------------------------------------------------------------


def snapshot(battle):
    """Everything a pause must leave untouched."""
    return (
        [(tank.transform.position.copy(), tank.transform.rotation) for tank in battle.battlefield.tanks],
        [tank.get_component(HealthComponent).current for tank in battle.battlefield.tanks],
        [shell.transform.position.copy() for shell in battle.projectiles()],
        battle.round.phase,
        battle.round.time_in_phase,
        battle.round.time_left_in_phase,
        dict(battle.match.scores),
        len(list(battle.battlefield.game_objects)),
    )


def paused_battle(settings=None):
    battle = Battle(settings or with_countdowns(), fight=False)
    battle.run_until(lambda: battle.state is BattleStateId.BATTLE)
    return battle


def test_a_battle_can_be_paused_and_resumed_into_the_same_state():
    battle = paused_battle()

    battle.toggle_pause()
    battle.update()
    assert battle.state is BattleStateId.PAUSED

    battle.toggle_pause()
    battle.update()
    assert battle.state is BattleStateId.BATTLE


def test_nothing_moves_fires_or_ticks_while_paused():
    battle = paused_battle()
    battle.press(1, MOVE=1.0)
    battle.fire(1)  # a shell is in flight
    battle.run(0.1)
    battle.toggle_pause()
    battle.update()
    frozen = snapshot(battle)

    battle.press(1, MOVE=1.0, ROTATE=1.0, SHOOT=1.0)
    battle.press(2, MOVE=1.0, SHOOT=1.0)
    battle.run(3.0)

    assert battle.state is BattleStateId.PAUSED
    assert snapshot(battle) == frozen


def test_after_resuming_the_game_continues_from_exactly_where_it_stopped():
    battle = paused_battle()
    battle.fire(1)
    battle.run(0.1)
    (shell,) = battle.projectiles()
    battle.toggle_pause()
    battle.update()
    stopped_at = shell.transform.position.copy()
    battle.run(2.0)

    battle.toggle_pause()
    battle.run(0.05)

    assert battle.state is BattleStateId.BATTLE
    assert shell.transform.position != stopped_at and not shell.is_destroyed


def test_the_countdown_does_not_run_down_while_paused():
    battle = Battle(with_countdowns(), fight=False)
    battle.run(0.5)
    left = battle.round.time_left_in_phase

    battle.toggle_pause()
    battle.run(5.0)
    assert battle.state is BattleStateId.PAUSED and battle.round.time_left_in_phase == left

    battle.toggle_pause()
    battle.update()
    assert battle.state is BattleStateId.COUNTDOWN


def test_the_wait_before_the_next_round_does_not_run_down_while_paused():
    battle = paused_battle()
    decide_round(battle, 1)
    battle.run_until(lambda: battle.round.phase is RoundPhase.FINISHED)
    battle.toggle_pause()
    battle.update()
    left = battle.match.time_until_next_round

    battle.run(5.0)

    assert battle.match.time_until_next_round == left and battle.match.current_round.number == 1
    battle.toggle_pause()
    battle.update()
    assert battle.state is BattleStateId.ROUND_END


def test_bonus_timers_do_not_run_while_paused():
    battle = paused_battle(with_countdowns(bonuses=BonusSettings(initial_delay=1.0)))
    battle.run(0.5)
    waiting = battle.battlefield.bonus_spawner.time_until_spawn

    battle.toggle_pause()
    battle.run(5.0)

    assert battle.battlefield.bonus_spawner.time_until_spawn == waiting and battle.live(Bonus) == []


def test_the_match_end_cannot_be_paused():
    battle = Battle(with_countdowns(total_rounds=1), fight=False)
    battle.run_until(lambda: battle.state is BattleStateId.BATTLE)
    decide_round(battle, 1)
    battle.run_until(lambda: battle.state is BattleStateId.MATCH_END)

    battle.toggle_pause()
    battle.update()

    assert battle.state is BattleStateId.MATCH_END


def test_either_player_can_pause_and_both_pressing_together_pauses_once():
    battle = paused_battle()

    battle.toggle_pause(player_id=2)
    battle.update()
    assert battle.state is BattleStateId.PAUSED

    battle.toggle_pause(player_id=1)
    battle.toggle_pause(player_id=2)
    battle.update()
    assert battle.state is BattleStateId.BATTLE


def test_pause_freezes_sound_effects_and_resume_continues_them_while_the_music_plays_on():
    battle = paused_battle()
    battle.mixer.play_music(MusicId.BACKGROUND)
    battle.update()  # engines are running
    music_calls = list(battle.backend.music.calls)

    battle.toggle_pause()
    battle.update()
    assert battle.mixer.effects_paused and battle.backend.playing() == []

    battle.toggle_pause()
    battle.update()
    assert not battle.mixer.effects_paused and battle.backend.playing()
    assert battle.backend.music.calls == music_calls


def test_the_paused_frame_shows_the_frozen_battle_with_the_pause_label():
    battle = paused_battle()
    battle.toggle_pause()
    battle.update()
    paused, world_only = pygame.Surface(SCREEN_SIZE), pygame.Surface(SCREEN_SIZE)

    battle.scene.render(paused)
    battle.battlefield.render(world_only)

    assert pygame.image.tobytes(paused, "RGB") != pygame.image.tobytes(world_only, "RGB")


# --- Lifecycle and cleanup ----------------------------------------------------------


def test_a_full_match_accumulates_no_tanks_objects_or_subscriptions():
    battle = Battle(with_countdowns(), fight=False)
    scenery = len(battle.live(Wall)) + len(battle.live(Obstacle))

    for shooters in ((1,), (2,), (1, 2), (1,), (2,)):
        battle.run_until(lambda: battle.state is BattleStateId.BATTLE)
        assert len(battle.battlefield.tanks) == 2
        assert len(battle.battlefield.physics.objects) == scenery + 2
        assert [battle.input.player(player).listener_count for player in (1, 2)] == [1, 1]
        decide_round(battle, *shooters)
    battle.run(10.0)  # explosions and smoke finish

    assert battle.state is BattleStateId.MATCH_END
    assert dict(battle.match.scores) == {1: 2, 2: 2} and battle.match.result.is_draw
    assert len(list(battle.battlefield.game_objects)) == scenery + len(battle.battlefield.tanks)


def test_leaving_the_scene_drops_its_input_subscriptions_and_resumes_paused_sounds():
    battle = paused_battle()
    battle.toggle_pause()
    battle.update()

    battle.scene.on_exit()

    assert [battle.input.player(player).listener_count for player in (1, 2)] == [0, 0]
    assert not battle.mixer.effects_paused
    battle.toggle_pause()  # reaches nobody
