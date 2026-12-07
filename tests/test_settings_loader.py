import json
from pathlib import Path

import pytest

from bonuses.bonus_type import BonusType
from paths import SETTINGS_FILE
from physics.collision_layers import CollisionLayer
from resources.asset_catalog import SoundId, SpriteId
from settings import (
    BattleSettings,
    DisplaySettings,
    GameSettings,
    HudSettings,
    LoadingSettings,
    SettingsError,
    load_settings,
)


def write_settings(directory: Path, content: object) -> Path:
    path = directory / "settings.json"
    path.write_text(json.dumps(content), encoding="utf-8")
    return path


def test_project_settings_file_is_valid():
    assert isinstance(load_settings(SETTINGS_FILE), GameSettings)


def test_values_from_file_are_loaded(tmp_path):
    path = write_settings(tmp_path, {"display": {"width": 1920, "height": 1080, "fps": 144}})

    assert load_settings(path).display == DisplaySettings(width=1920, height=1080, fps=144)


@pytest.mark.parametrize(
    "content",
    [
        pytest.param({}, id="empty file"),
        pytest.param({"display": {}}, id="empty section"),
    ],
)
def test_missing_keys_fall_back_to_defaults(tmp_path, content):
    assert load_settings(write_settings(tmp_path, content)) == GameSettings()


def test_partially_specified_section_keeps_defaults_for_the_rest(tmp_path):
    path = write_settings(tmp_path, {"display": {"fps": 30}})

    assert load_settings(path).display == DisplaySettings(fps=30)


@pytest.mark.parametrize(
    ("display", "expected_message"),
    [
        pytest.param({"width": "1280"}, "display.width' must be of type int", id="string instead of int"),
        pytest.param({"fps": 60.5}, "display.fps' must be of type int", id="float instead of int"),
        pytest.param({"fps": True}, "display.fps' must be of type int", id="bool instead of int"),
        pytest.param({"width": 100}, "display.width' must be >= 640", id="width below minimum"),
        pytest.param({"height": 0}, "display.height' must be >= 480", id="height below minimum"),
        pytest.param({"height": 479}, "display.height' must be >= 480", id="too short for the menus"),
        pytest.param({"fps": 0}, "display.fps' must be >= 1", id="fps below minimum"),
        pytest.param({"fps": 1000}, "display.fps' must be <= 240", id="fps above maximum"),
        pytest.param({"widht": 1280}, "Unknown setting(s) in 'display': widht", id="typo in key"),
    ],
)
def test_invalid_display_values_are_rejected(tmp_path, display, expected_message):
    path = write_settings(tmp_path, {"display": display})

    with pytest.raises(SettingsError) as error:
        load_settings(path)

    assert expected_message in str(error.value)


# Narrow enough for the smallest window, so display bounds are tested on their own.
NARROW_HUD = {"player_panel_width": 200, "match_panel_width": 100}


@pytest.mark.parametrize(
    ("key", "value"),
    [("width", 640), ("height", 480), ("fps", 1), ("fps", 240)],
    ids=["width at minimum", "height at minimum", "fps at minimum", "fps at maximum"],
)
def test_boundary_values_are_accepted(tmp_path, key, value):
    path = write_settings(tmp_path, {"display": {key: value}, "ui": {"hud": NARROW_HUD}})

    assert getattr(load_settings(path).display, key) == value


def test_a_hud_wider_than_the_window_is_rejected_with_the_width_it_needs(tmp_path):
    # Default panels: 2 x 4 + 2 x 400 + 200 + 2 x 6 = 1020 px.
    path = write_settings(tmp_path, {"display": {"width": 1019}})

    with pytest.raises(SettingsError, match="the HUD needs 1020 px but display.width is 1019"):
        load_settings(path)


def test_a_hud_exactly_as_wide_as_the_window_is_accepted(tmp_path):
    path = write_settings(tmp_path, {"display": {"width": 1020}})

    assert load_settings(path).ui.hud.strip_width == load_settings(path).display.width


def test_unknown_section_is_rejected(tmp_path):
    path = write_settings(tmp_path, {"graphics": {}})

    with pytest.raises(SettingsError, match="Unknown setting.*<root>.*graphics"):
        load_settings(path)


@pytest.mark.parametrize(
    ("content", "location"),
    [([1, 2], "<root>"), ({"display": 5}, "display")],
    ids=["root is a list", "section is a number"],
)
def test_non_object_sections_are_rejected(tmp_path, content, location):
    with pytest.raises(SettingsError, match=f"'{location}' must be a JSON object"):
        load_settings(write_settings(tmp_path, content))


def test_missing_file_raises_settings_error(tmp_path):
    with pytest.raises(SettingsError, match="not found"):
        load_settings(tmp_path / "absent.json")


def test_malformed_json_reports_line_number(tmp_path):
    path = tmp_path / "settings.json"
    path.write_text('{\n  "display": {,}\n}', encoding="utf-8")

    with pytest.raises(SettingsError, match="line 2"):
        load_settings(path)


def test_loaded_settings_are_immutable(tmp_path):
    settings = load_settings(write_settings(tmp_path, {}))

    with pytest.raises(AttributeError):
        settings.display.fps = 1


def test_loading_section_is_loaded(tmp_path):
    path = write_settings(tmp_path, {"loading": {"min_loading_duration": 2.5, "dots_step_interval": 0.3}})

    assert load_settings(path).loading == LoadingSettings(min_loading_duration=2.5, dots_step_interval=0.3)


def test_integer_duration_is_accepted_as_float(tmp_path):
    loading = load_settings(write_settings(tmp_path, {"loading": {"min_loading_duration": 2}})).loading

    assert loading.min_loading_duration == 2.0
    assert isinstance(loading.min_loading_duration, float)


@pytest.mark.parametrize(
    ("loading", "expected_message"),
    [
        pytest.param({"min_loading_duration": -1.0}, "min_loading_duration' must be >= 0.0", id="negative duration"),
        pytest.param({"min_loading_duration": "1s"}, "must be of type float", id="string duration"),
        pytest.param({"dots_step_interval": 0.0}, "dots_step_interval' must be >= 0.05", id="zero interval"),
    ],
)
def test_invalid_loading_values_are_rejected(tmp_path, loading, expected_message):
    with pytest.raises(SettingsError) as error:
        load_settings(write_settings(tmp_path, {"loading": loading}))

    assert expected_message in str(error.value)


def test_zero_minimum_duration_is_allowed(tmp_path):
    path = write_settings(tmp_path, {"loading": {"min_loading_duration": 0.0}})

    assert load_settings(path).loading.min_loading_duration == 0.0


def player_entry(player_id, sprite="BLUE_TANK"):
    return {"player_id": player_id, "tank_sprite": sprite}


def test_project_settings_configure_blue_and_red_players():
    players = load_settings(SETTINGS_FILE).battle.players

    assert [(player.player_id, player.tank_sprite) for player in players] == [
        (1, SpriteId.BLUE_TANK),
        (2, SpriteId.RED_TANK),
    ]


def test_player_list_is_loaded_with_sprite_names_mapped_to_enum(tmp_path):
    path = write_settings(tmp_path, {"battle": {"players": [player_entry(1), player_entry(2, "RED_TANK")]}})

    first, second = load_settings(path).battle.players

    assert (first.tank_sprite, second.tank_sprite) == (SpriteId.BLUE_TANK, SpriteId.RED_TANK)


@pytest.mark.parametrize(
    ("battle", "expected_message"),
    [
        pytest.param(
            {"players": [player_entry(1), player_entry(2, "PURPLE_TANK")]},
            "battle.players[1].tank_sprite' must be one of",
            id="unknown sprite name",
        ),
        pytest.param({"players": [player_entry(1)]}, "must contain at least 2 item(s), got 1", id="one player"),
        pytest.param(
            {"players": [player_entry(1), player_entry(2), player_entry(3)]},
            "must contain at most 2 item(s), got 3",
            id="three players",
        ),
        pytest.param({"players": {"one": 1}}, "battle.players' must be of type list", id="players not a list"),
        pytest.param(
            {"players": [player_entry(1), player_entry(1)]},
            "player ids must be unique",
            id="duplicate player ids",
        ),
        pytest.param(
            {"players": [player_entry(1), {**player_entry(2), "spawn_position": {"x": 1, "y": 2}}]},
            "Unknown setting(s) in 'battle.players[1]': spawn_position",
            id="spawn points belong to the level",
        ),
        pytest.param(
            {"arena": {"crate": {"sprite": "CRATE", "collider_kind": "CIRCLE"}}},
            "battle.arena.crate.collider_kind' must be one of",
            id="unknown obstacle collider kind",
        ),
        pytest.param(
            {"arena": {"pixel_mask_alpha_threshold": 255}},
            "battle.arena.pixel_mask_alpha_threshold' must be <= 254",
            id="alpha threshold keeps no pixel",
        ),
        pytest.param({"arena": {"three_rocks": {"sprite": "THREE_ROCKS", "size": 0}}}, "battle.arena.three_rocks.size' must be >=", id="zero obstacle size"),
        pytest.param({"tank": {"scale": 0}}, "battle.tank.scale' must be >= 0.05", id="zero tank scale"),
        pytest.param({"physics": {"update_rate_hz": 0}}, "battle.physics.update_rate_hz' must be >=", id="zero physics rate"),
        pytest.param({"physics": {"max_substeps": 0}}, "battle.physics.max_substeps' must be >= 1", id="no substeps"),
        pytest.param({"physics": {"restitution": 1.5}}, "battle.physics.restitution' must be <= 1", id="restitution above one"),
        pytest.param({"tank": {"mass": 0}}, "battle.tank.mass' must be >=", id="zero mass"),
        pytest.param(
            {"tank": {"movement": {"max_forward_speed": -5}}},
            "battle.tank.movement.max_forward_speed' must be >=",
            id="negative max speed",
        ),
        pytest.param(
            {"tank": {"collider": {"layer": "WALL"}}},
            "battle.tank.collider.layer",
            id="unknown collision layer",
        ),
        pytest.param(
            {"tank": {"dust": {"opacity": 2}}}, "battle.tank.dust.opacity' must be <= 1", id="dust opacity above one"
        ),
        pytest.param(
            {"tank": {"weapon": {"ammunition": {"maximum": 5, "initial": 6}}}},
            "initial ammunition (6) exceeds the maximum (5)",
            id="more initial ammunition than fits",
        ),
        pytest.param({"tank": {"weapon": {"cooldown": -1}}}, "battle.tank.weapon.cooldown' must be >= 0", id="negative cooldown"),
        pytest.param(
            {"tank": {"weapon": {"projectile": {"lifetime": 0}}}},
            "battle.tank.weapon.projectile.lifetime' must be >=",
            id="zero projectile lifetime",
        ),
        pytest.param({"tank": {"max_health": 0}}, "battle.tank.max_health' must be >= 1", id="zero health"),
        pytest.param(
            {"effects": {"target_hit": {"effects": ["FIREWORKS"], "sound": "EXPLOSION"}}},
            "battle.effects.target_hit.effects[0]",
            id="unknown effect",
        ),
        pytest.param(
            {"effects": {"smoke": {"frame_duration": 0.5}}},
            "Missing required setting(s) in 'battle.effects.smoke': sheet",
            id="effect without sheet",
        ),
        pytest.param(
            {"tank": {"engine_sound": {"engine_sound": "HORN"}}},
            "battle.tank.engine_sound.engine_sound",
            id="unknown engine sound",
        ),
    ],
)
def test_invalid_battle_settings_are_rejected(tmp_path, battle, expected_message):
    with pytest.raises(SettingsError) as error:
        load_settings(write_settings(tmp_path, {"battle": battle}))

    assert expected_message in str(error.value)


def keyboard_player(player_id, **overrides):
    entry = {
        "player_id": player_id,
        "device": "KEYBOARD",
        "keyboard": [{"action": "SHOOT", "positive": ["space"]}],
    }
    entry.update(overrides)
    return entry


def test_input_section_maps_names_to_devices_actions_and_controls(tmp_path):
    controller_player = {
        "player_id": 2,
        "device": "CONTROLLER",
        "controller_slot": 0,
        "controller": [{"action": "MOVE", "axes": ["LEFT_STICK_Y"], "positive_buttons": ["DPAD_UP"]}],
    }
    path = write_settings(tmp_path, {"input": {"players": [keyboard_player(1), controller_player]}})

    first, second = load_settings(path).input.players

    assert first.keyboard[0].positive == ("space",)
    assert second.device.name == "CONTROLLER"
    assert [axis.name for axis in second.controller[0].axes] == ["LEFT_STICK_Y"]


@pytest.mark.parametrize(
    ("input_section", "expected_message"),
    [
        pytest.param(
            {"players": [keyboard_player(1, keyboard=[{"positive": ["w"]}]), keyboard_player(2)]},
            "Missing required setting(s) in 'input.players[0].keyboard[0]': action",
            id="binding without action",
        ),
        pytest.param(
            {"players": [keyboard_player(1, keyboard=[{"action": "MOVE", "positive": []}]), keyboard_player(2)]},
            "keyboard[0].positive' must contain at least 1 item(s)",
            id="binding without keys",
        ),
        pytest.param(
            {"players": [keyboard_player(1, keyboard=[{"action": "SHOOT", "positive": ["q"], "negative": ["e"]}]),
                         keyboard_player(2)]},
            "button action SHOOT cannot have negative keys",
            id="button with negative key",
        ),
        pytest.param(
            {"players": [keyboard_player(1, controller=[{"action": "MOVE"}]), keyboard_player(2)]},
            "binding for MOVE has no axes or buttons",
            id="empty controller binding",
        ),
        pytest.param(
            {"players": [keyboard_player(1, controller=[{"action": "SHOOT", "axes": ["R2"]}]), keyboard_player(2)]},
            "button action SHOOT can only use positive buttons",
            id="button bound to an axis",
        ),
        pytest.param(
            {"players": [keyboard_player(1, keyboard=[{"action": "SHOOT", "positive": ["q"]},
                                                       {"action": "SHOOT", "positive": ["e"]}]),
                         keyboard_player(2)]},
            "duplicated: SHOOT",
            id="action bound twice",
        ),
        pytest.param(
            {"players": [keyboard_player(1, device="GAMEPAD"), keyboard_player(2)]},
            "device' must be one of: KEYBOARD, CONTROLLER",
            id="unknown device",
        ),
        pytest.param(
            {"players": [keyboard_player(1, device="CONTROLLER", controller_slot=0),
                         keyboard_player(2, device="CONTROLLER", controller_slot=0)]},
            "must use different controller slots",
            id="two players on one controller",
        ),
        pytest.param(
            {"players": [keyboard_player(1)]},
            "no input configuration for battle player(s) [2]",
            id="battle player without input",
        ),
        pytest.param(
            {"controller_response": {"dead_zone": 0.95}},
            "dead_zone' must be <= 0.9",
            id="dead zone too large",
        ),
    ],
)
def test_invalid_input_settings_are_rejected(tmp_path, input_section, expected_message):
    with pytest.raises(SettingsError) as error:
        load_settings(write_settings(tmp_path, {"input": input_section}))

    assert expected_message in str(error.value)


def test_physics_and_tank_sections_are_loaded(tmp_path):
    battle = {
        "physics": {"update_rate_hz": 60, "restitution": 0.25},
        "tank": {
            "collider": {"width": 40, "offset": {"x": 1, "y": -3}, "mask": ["TANK", "BOUNDARY"]},
            "movement": {"max_forward_speed": 250},
        },
    }

    loaded = load_settings(write_settings(tmp_path, {"battle": battle})).battle

    assert (loaded.physics.update_rate_hz, loaded.physics.restitution) == (60, 0.25)
    assert loaded.tank.collider.width == 40
    assert (loaded.tank.collider.offset.x, loaded.tank.collider.offset.y) == (1, -3)
    assert loaded.tank.collider.mask == (CollisionLayer.TANK, CollisionLayer.BOUNDARY)
    assert loaded.tank.movement.max_forward_speed == 250


def test_combat_sections_are_loaded(tmp_path):
    battle = {
        "tank": {"max_health": 150, "weapon": {"cooldown": 0.2, "projectile": {"speed": 900, "sprite": "SHELL"}}},
        "effects": {"explosion": {"sheet": "EXPLOSION", "size": 80}},
    }

    loaded = load_settings(write_settings(tmp_path, {"battle": battle})).battle

    assert loaded.tank.max_health == 150
    assert (loaded.tank.weapon.cooldown, loaded.tank.weapon.projectile.speed) == (0.2, 900)
    assert loaded.effects.explosion.size == 80


def test_audio_section_is_loaded(tmp_path):
    audio = {"effects_volume": 0.5, "music_volume": 0.1, "muted": True, "mute_key": "f9", "channels": 32}

    loaded = load_settings(write_settings(tmp_path, {"audio": audio})).audio

    assert (loaded.effects_volume, loaded.music_volume, loaded.muted, loaded.mute_key, loaded.channels) == (
        0.5,
        0.1,
        True,
        "f9",
        32,
    )


@pytest.mark.parametrize(
    ("audio", "expected_message"),
    [
        pytest.param({"effects_volume": 1.5}, "audio.effects_volume' must be <= 1", id="effects too loud"),
        pytest.param({"music_volume": -0.1}, "audio.music_volume' must be >= 0", id="negative music volume"),
        pytest.param({"channels": 4}, "audio.channels' must be >= 8", id="too few channels"),
        pytest.param({"muted": "yes"}, "audio.muted' must be of type bool", id="mute not a bool"),
        pytest.param({"mute_key": "SPACE"}, "mute key 'SPACE' is also bound to player 1", id="mute key taken"),
    ],
)
def test_invalid_audio_settings_are_rejected(tmp_path, audio, expected_message):
    with pytest.raises(SettingsError) as error:
        load_settings(write_settings(tmp_path, {"audio": audio}))

    assert expected_message in str(error.value)


def test_round_and_health_bar_sections_are_loaded(tmp_path):
    battle = {
        "rounds": {"ending_duration": 2.0, "result_duration": 4.5, "draw_sound": "EXPLOSION"},
        "tank": {"health_bar": {"width": 80, "offset": 60, "low_health_fraction": 0.5}},
    }

    loaded = load_settings(write_settings(tmp_path, {"battle": battle})).battle

    rounds, bar = loaded.rounds, loaded.tank.health_bar
    assert (rounds.ending_duration, rounds.result_duration, rounds.draw_sound) == (2.0, 4.5, SoundId.EXPLOSION)
    assert (bar.width, bar.offset, bar.low_health_fraction) == (80, 60, 0.5)


def test_match_rules_and_round_countdown_are_loaded(tmp_path):
    battle = {
        "match": {"total_rounds": 3, "start_countdown": 6.0, "points_per_round_win": 2},
        "rounds": {"countdown_duration": 2.5},
    }

    loaded = load_settings(write_settings(tmp_path, {"battle": battle})).battle

    match = loaded.match
    assert (match.total_rounds, match.start_countdown, match.points_per_round_win) == (3, 6.0, 2)
    assert loaded.rounds.countdown_duration == 2.5


def test_by_default_a_match_is_five_rounds_and_its_countdown_is_longer_than_a_rounds():
    battle = BattleSettings()

    assert battle.match.total_rounds == 5
    assert battle.match.start_countdown > battle.rounds.countdown_duration


@pytest.mark.parametrize(
    ("battle", "expected_message"),
    [
        pytest.param({"match": {"total_rounds": 0}}, "match.total_rounds' must be >= 1", id="no rounds"),
        pytest.param(
            {"match": {"points_per_round_win": 0}}, "match.points_per_round_win' must be >= 1", id="worthless win"
        ),
        pytest.param({"match": {"start_countdown": -1}}, "match.start_countdown' must be >= 0", id="negative start delay"),
        pytest.param(
            {"match": {"start_countdown": 2.0}, "rounds": {"countdown_duration": 3.0}},
            "'battle.match.start_countdown' (2.0) must be at least 'battle.rounds.countdown_duration' (3.0)",
            id="start delay shorter than the countdown",
        ),
        pytest.param(
            {"rounds": {"countdown_duration": -1}}, "rounds.countdown_duration' must be >= 0", id="negative countdown"
        ),
        pytest.param(
            {"rounds": {"ending_duration": -1}}, "rounds.ending_duration' must be >= 0", id="negative ending"
        ),
        pytest.param({"rounds": {"victory_sound": "FANFARE"}}, "rounds.victory_sound' must be one of", id="bad sound"),
        pytest.param({"tank": {"health_bar": {"width": 0}}}, "health_bar.width' must be >= 1", id="zero width"),
        pytest.param(
            {"tank": {"health_bar": {"low_health_fraction": 2}}},
            "health_bar.low_health_fraction' must be <= 1",
            id="threshold above full health",
        ),
    ],
)
def test_invalid_round_and_health_bar_settings_are_rejected(tmp_path, battle, expected_message):
    with pytest.raises(SettingsError) as error:
        load_settings(write_settings(tmp_path, {"battle": battle}))

    assert expected_message in str(error.value)


def test_bonus_section_is_loaded(tmp_path):
    bonuses = {
        "max_active": 4,
        "pool": ["SHIELD", "SHIELD", "HEALTH"],
        "speed": {"multiplier": 2.0, "duration": 3},
        "weapon": {"ammunition": 5},
    }

    loaded = load_settings(write_settings(tmp_path, {"battle": {"bonuses": bonuses}})).battle.bonuses

    assert loaded.max_active == 4
    assert loaded.pool == (BonusType.SHIELD, BonusType.SHIELD, BonusType.HEALTH)
    assert (loaded.speed.multiplier, loaded.speed.duration, loaded.weapon.ammunition) == (2.0, 3, 5)


@pytest.mark.parametrize(
    ("bonuses", "expected_message"),
    [
        pytest.param({"max_active": 0}, "bonuses.max_active' must be >= 1", id="no bonuses allowed"),
        pytest.param({"spawn_attempts": 0}, "bonuses.spawn_attempts' must be >= 1", id="no attempts"),
        pytest.param({"pool": []}, "bonuses.pool' must contain at least 1", id="empty pool"),
        pytest.param({"pool": ["LASER"]}, "must be one of", id="unknown type"),
        pytest.param({"speed": {"multiplier": 0.5}}, "speed.multiplier' must be >= 1", id="slowdown"),
        pytest.param({"shield": {"duration": 0}}, "shield.duration' must be >= 0.1", id="instant shield"),
    ],
)
def test_invalid_bonus_settings_are_rejected(tmp_path, bonuses, expected_message):
    with pytest.raises(SettingsError) as error:
        load_settings(write_settings(tmp_path, {"battle": {"bonuses": bonuses}}))

    assert expected_message in str(error.value)


# --- UI section -----------------------------------------------------------------------


def test_the_ui_section_is_loaded_apart_from_gameplay_settings(tmp_path):
    ui = {"hud": {"font_size": 14, "fight_message_duration": 1.0}, "menu": {"volume_step": 0.05, "confirm_sound": "VICTORY"}}

    loaded = load_settings(write_settings(tmp_path, {"ui": ui})).ui

    assert (loaded.hud.font_size, loaded.hud.fight_message_duration) == (14, 1.0)
    assert (loaded.menu.volume_step, loaded.menu.confirm_sound) == (0.05, SoundId.VICTORY)
    assert loaded.hud.icon_size == HudSettings().icon_size  # left out: the default


@pytest.mark.parametrize(
    ("ui", "expected_message"),
    [
        pytest.param({"hud": {"font_size": 2}}, "hud.font_size' must be >= 6", id="unreadable font"),
        pytest.param({"hud": {"low_health_fraction": 1.5}}, "hud.low_health_fraction' must be <= 1.0", id="bad fraction"),
        pytest.param({"menu": {"volume_step": 0}}, "menu.volume_step' must be >= 0.01", id="volume step of nothing"),
        pytest.param({"menu": {"navigate_sound": "BEEP"}}, "menu.navigate_sound' must be one of", id="unknown sound"),
        pytest.param({"menu": {"buton_width": 300}}, "Unknown setting(s) in 'ui.menu': buton_width", id="typo"),
    ],
)
def test_invalid_ui_settings_are_reported_by_name(tmp_path, ui, expected_message):
    with pytest.raises(SettingsError) as error:
        load_settings(write_settings(tmp_path, {"ui": ui}))

    assert expected_message in str(error.value)
