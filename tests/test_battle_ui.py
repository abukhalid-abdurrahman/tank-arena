"""The UI inside a real (headless) battle: HUD data, per-state presentation, pause menu, restart and leaving."""

import dataclasses

import pygame
import pytest

from battle_fixtures import FRAME, QUICK_ROUNDS, SCREEN_SIZE, Battle, quick_battle_settings
from bonuses.bonus import Bonus
from components.ammunition_component import AmmunitionComponent
from components.health_component import HealthComponent
from components.status_effects_component import StatusEffectsComponent
from rounds.round_lifecycle import RoundPhase
from scenes.battle_states import BattlePlayState, BattleStateId, CountdownState, MatchEndState, RoundEndState
from scenes.scene_id import SceneId
from settings import BonusSettings, MatchSettings, MenuSettings, TankSettings, UiSettings
from status.status_effect import Stat, StatusEffect, StatusEffectId
from ui.hud import HudSection
from ui.pause_menu import PauseChoice

ONE_HIT = dataclasses.replace(TankSettings(), max_health=TankSettings().weapon.projectile.damage)
START_COUNTDOWN, ROUND_COUNTDOWN = 2.0, 1.0
SHIELD = StatusEffect(StatusEffectId.SHIELD, 5.0, {Stat.DAMAGE_TAKEN: 0.0})
CHOICE_ORDER = (PauseChoice.RESUME, PauseChoice.RESTART, PauseChoice.MAIN_MENU, PauseChoice.EXIT)


def battle_settings(**overrides):
    countdowns = {
        "match": MatchSettings(start_countdown=START_COUNTDOWN),
        "rounds": dataclasses.replace(QUICK_ROUNDS, countdown_duration=ROUND_COUNTDOWN),
    }
    return quick_battle_settings(**{**countdowns, **overrides})


def instant_settings(total_rounds):
    """No countdowns at all and one-shot kills: whole rounds in a few frames."""
    return quick_battle_settings(tank=ONE_HIT, match=MatchSettings(total_rounds=total_rounds, start_countdown=0.0))


def fighting(settings=None, ui=None):
    battle = Battle(settings or battle_settings(), fight=False, ui=ui)
    battle.run_until(lambda: battle.state is BattleStateId.BATTLE)
    return battle


def status_of(battle, player_id):
    return {status.player_id: status for status in battle.battlefield.player_statuses()}[player_id]


def pause(battle, player_id=1):
    battle.toggle_pause(player_id)
    battle.update()
    assert battle.state is BattleStateId.PAUSED


def choose(battle, choice, player_id=1):
    """In the open pause menu: move down to ``choice`` and press Fire."""
    for _ in range(CHOICE_ORDER.index(choice)):
        battle.navigate(player_id, -1)
    battle.tap(player_id, "SHOOT")


# --- The HUD reads the real game ------------------------------------------------------


def test_the_hud_data_follows_damage_shots_bonuses_and_destruction():
    battle = fighting()
    tank_1, tank_2 = battle.tank(1), battle.tank(2)

    tank_2.get_component(HealthComponent).take_damage(25)
    battle.fire(1)
    tank_1.get_component(StatusEffectsComponent).apply(SHIELD)
    first, second = status_of(battle, 1), status_of(battle, 2)
    assert (second.health, second.max_health) == (75, 100)
    assert first.ammunition == first.max_ammunition - 1
    assert [effect.effect_id for effect in first.effects] == [StatusEffectId.SHIELD]

    tank_2.get_component(HealthComponent).take_damage(1000)
    assert status_of(battle, 2).is_destroyed


def test_a_bonus_timer_counts_down_and_disappears_from_the_hud_when_it_expires():
    battle = fighting()
    battle.tank(1).get_component(StatusEffectsComponent).apply(SHIELD)

    battle.run(1.0)
    (timer,) = status_of(battle, 1).effects
    battle.run(SHIELD.duration)

    assert timer.remaining == pytest.approx(SHIELD.duration - 1.0, abs=2 * FRAME)
    assert status_of(battle, 1).effects == ()


def test_the_weapon_bonus_refill_shows_in_the_ammunition():
    battle = fighting()
    ammunition = battle.tank(1).get_component(AmmunitionComponent)
    for _ in range(5):
        ammunition.consume()

    ammunition.refill(5)

    assert status_of(battle, 1).ammunition == ammunition.maximum


@pytest.mark.parametrize(
    "state, sections",
    [
        (CountdownState, HudSection.ALL),
        (BattlePlayState, HudSection.ALL),
        (RoundEndState, HudSection.MATCH | HudSection.HEALTH),
        (MatchEndState, HudSection.MATCH),
    ],
    ids=["countdown", "battle", "round end", "match end"],
)
def test_each_state_declares_which_hud_sections_it_shows(state, sections):
    assert state.hud_sections == sections


def test_the_round_shown_is_the_rounds_own_number_through_countdown_battle_and_result():
    battle = Battle(instant_settings(total_rounds=2), fight=False)
    seen = set()

    while battle.state is not BattleStateId.MATCH_END:
        current = battle.match.current_round
        seen.add((battle.state, current.number if current else 1))
        if battle.state is BattleStateId.BATTLE and battle.round.outcome is None:
            battle.fire(1)
        else:
            battle.update()

    assert {state for state, number in seen if number == 1} >= {
        BattleStateId.COUNTDOWN,
        BattleStateId.BATTLE,
        BattleStateId.ROUND_END,
    }
    assert (BattleStateId.COUNTDOWN, 2) in seen and (BattleStateId.ROUND_END, 2) in seen


def center_differs_from_the_world(battle):
    with_ui, world = pygame.Surface(SCREEN_SIZE), pygame.Surface(SCREEN_SIZE)
    battle.scene.render(with_ui)
    battle.battlefield.render(world)
    center = pygame.Rect(0, 0, 200, 60)
    center.center = (SCREEN_SIZE[0] // 2, SCREEN_SIZE[1] // 2)
    return pygame.image.tobytes(with_ui.subsurface(center), "RGB") != pygame.image.tobytes(world.subsurface(center), "RGB")


def test_fight_is_shown_when_the_countdown_ends_and_then_goes_away():
    battle = fighting()
    assert center_differs_from_the_world(battle)

    battle.run(UiSettings().hud.fight_message_duration + FRAME)

    assert not center_differs_from_the_world(battle)


# --- Pause menu -----------------------------------------------------------------------


def test_the_player_who_paused_owns_the_menu_and_the_other_player_cannot_use_it():
    battle = fighting()
    pause(battle, player_id=2)
    menu = battle.scene.context.pause_menu

    battle.navigate(1, -1)
    battle.tap(1, "SHOOT")
    battle.toggle_pause(1)
    battle.update()
    assert (battle.state, menu.owner_id, menu.menu.selected.item_id) == (BattleStateId.PAUSED, 2, PauseChoice.RESUME)

    battle.navigate(2, -1)
    assert menu.menu.selected.item_id is PauseChoice.RESTART


@pytest.mark.parametrize("how", ["fire on resume", "pause button"])
def test_resume_continues_the_paused_state_exactly_where_it_stopped(how):
    battle = fighting()
    battle.press(1, MOVE=1.0)
    battle.run(0.2)
    pause(battle)
    battle.press(1, MOVE=0.0)
    frozen_at = battle.tank(1).transform.position.copy()
    battle.run(1.0)
    assert battle.tank(1).transform.position == frozen_at

    if how == "fire on resume":
        choose(battle, PauseChoice.RESUME)
    else:
        battle.toggle_pause(1)
    battle.update()

    # Back in the fight on the very next frame, and the tank still has the
    # momentum it had when the game was paused: it keeps rolling forward.
    assert battle.state is BattleStateId.BATTLE
    assert battle.tank(1).transform.position.x > frozen_at.x


def test_navigating_the_pause_menu_moves_no_tank():
    battle = fighting()
    pause(battle)
    positions = [tank.transform.position.copy() for tank in battle.battlefield.tanks]

    for direction in (-1, -1, 1, -1):
        battle.navigate(1, direction)
        battle.update()

    assert [tank.transform.position for tank in battle.battlefield.tanks] == positions


def test_the_fire_press_that_chose_resume_does_not_also_fire_a_shell():
    battle = fighting()
    pause(battle)

    battle.press(1, SHOOT=1.0)  # pressed (Resume) and still held on the next frames
    battle.run(0.5)
    assert battle.state is BattleStateId.BATTLE and battle.projectiles() == []

    battle.press(1, SHOOT=0.0)
    battle.fire(1)
    assert len(battle.projectiles()) == 1


def test_restart_starts_a_new_match_from_round_one_with_a_clean_world():
    battle = fighting(battle_settings(tank=ONE_HIT, bonuses=BonusSettings(initial_delay=0.1)))
    battle.fire(1)
    battle.run_until(lambda: battle.state is BattleStateId.COUNTDOWN)
    battle.run_until(lambda: battle.state is BattleStateId.BATTLE)
    battle.run(0.5)  # a bonus is on the field
    battle.tank(2).get_component(StatusEffectsComponent).apply(SHIELD)
    battle.fire(2)
    assert battle.match.scores[1] == 1 and battle.match.current_round.number == 2
    assert battle.live(Bonus) and battle.projectiles()

    pause(battle)
    choose(battle, PauseChoice.RESTART)
    battle.update()
    battle.update()  # round 1 prepares the world on its first update

    assert battle.state is BattleStateId.COUNTDOWN
    assert dict(battle.match.scores) == {1: 0, 2: 0} and battle.match.current_round.number == 1
    assert battle.match.current_round.time_left_in_phase == pytest.approx(START_COUNTDOWN, abs=2 * FRAME)
    assert battle.projectiles() == [] and battle.live(Bonus) == []
    for player_id in (1, 2):
        status = status_of(battle, player_id)
        assert (status.health, status.ammunition, status.effects) == (status.max_health, status.max_ammunition, ())


def test_main_menu_leaves_the_battle_and_leaving_cleans_everything_up():
    battle = fighting()
    battle.fire(1)
    pause(battle)

    choose(battle, PauseChoice.MAIN_MENU)
    next_scene = battle.scene.update(FRAME)
    battle.scene.on_exit()

    assert next_scene is SceneId.MAIN_MENU
    assert [battle.input.player(player).listener_count for player in (1, 2)] == [0, 0]
    assert all(game_object.is_destroyed for game_object in battle.battlefield.game_objects)
    assert not battle.mixer.effects_paused and battle.mixer.active_loops == 0


def test_exit_asks_the_application_to_quit_and_changes_nothing_else():
    battle = fighting()
    pause(battle)

    choose(battle, PauseChoice.EXIT)
    battle.update()

    assert battle.quit_requests == 1 and battle.state is BattleStateId.PAUSED


def test_repeated_pausing_accumulates_nothing():
    battle = fighting()
    context = battle.scene.context
    text_counts = []
    for _ in range(10):
        pause(battle)
        battle.scene.render(pygame.Surface(SCREEN_SIZE))
        battle.toggle_pause(1)
        battle.update()
        text_counts.append(context.hud.rendered_text_count)

    assert [battle.input.player(player).listener_count for player in (1, 2)] == [1, 1]
    assert not context.pause_menu.is_open and not battle.mixer.effects_paused
    assert len(set(text_counts[1:])) == 1  # after the first round trip, nothing new is rendered


# --- Match end ------------------------------------------------------------------------


def finished_match(ui=None):
    battle = Battle(instant_settings(total_rounds=1), fight=False, ui=ui)
    battle.run_until(lambda: battle.state is BattleStateId.BATTLE)
    battle.fire(1)
    battle.run_until(lambda: battle.state is BattleStateId.MATCH_END)
    return battle


def test_after_the_match_fire_continues_to_the_main_menu_once_the_result_has_been_seen():
    delay = 1.0
    battle = finished_match(UiSettings(menu=MenuSettings(match_end_continue_delay=delay)))

    battle.tap(1, "SHOOT")
    assert battle.scene.update(FRAME) is None

    battle.run(delay)
    battle.tap(2, "SHOOT")
    assert battle.scene.update(FRAME) is SceneId.MAIN_MENU


def test_the_match_end_never_starts_another_round():
    battle = finished_match()

    battle.run(10.0)

    assert battle.state is BattleStateId.MATCH_END and battle.match.current_round.phase is RoundPhase.FINISHED
    assert battle.match.completed_rounds == 1
