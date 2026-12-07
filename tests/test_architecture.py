"""Architecture guards: dependency rules between layers, checked by reading each module's imports.

These tests protect the boundaries the design relies on. For example,
the physics package stays generic: if someone makes it import Tank, a
test fails instead of the coupling quietly spreading.
"""

import ast
from pathlib import Path
from typing import Tuple, get_type_hints

import pytest

from battle.player_status import PlayerStatus
from status.status_effect import StatusEffectTimer

SOURCE_ROOT = Path(__file__).resolve().parent.parent / "src"


def imported_modules(relative_path):
    tree = ast.parse((SOURCE_ROOT / relative_path).read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            yield from (alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            yield node.module


def modules_in(package):
    return sorted(path.relative_to(SOURCE_ROOT) for path in (SOURCE_ROOT / package).glob("*.py"))


def forbidden_imports(relative_path, forbidden_prefixes):
    return [
        module
        for module in imported_modules(relative_path)
        if any(module == prefix or module.startswith(prefix + ".") for prefix in forbidden_prefixes)
    ]


@pytest.mark.parametrize("module", modules_in("physics"), ids=str)
def test_physics_knows_nothing_about_tanks_input_scenes_or_rendering(module):
    forbidden = (
        "game_objects.tank",
        "game_objects.tank_factory",
        "components.tank_movement_component",
        "components.sprite_component",
        "input_system",
        "scenes",
        "resources",
        "effects",
    )
    assert forbidden_imports(module, forbidden) == []


def test_tank_movement_reads_logical_input_and_leaves_collisions_to_physics():
    forbidden = ("pygame", "input_system.devices", "input_system.input_sources", "physics", "components.collider_component")
    assert forbidden_imports(Path("components/tank_movement_component.py"), forbidden) == []


@pytest.mark.parametrize(
    "module",
    ["components/track_marks_component.py", "components/dust_component.py", "components/engine_sound_component.py"],
)
def test_effects_do_not_depend_on_input_or_movement_logic(module):
    forbidden = ("input_system", "components.tank_movement_component", "physics")
    assert forbidden_imports(Path(module), forbidden) == []


def test_game_loop_has_no_physics_or_tank_logic():
    forbidden = ("physics", "components", "game_objects")
    assert forbidden_imports(Path("main.py"), forbidden) == []


COMBAT_MODULES = [
    *modules_in("combat"),
    Path("components/weapon_component.py"),
    Path("components/projectile_component.py"),
    Path("components/health_component.py"),
    Path("components/ammunition_component.py"),
    Path("components/lifetime_component.py"),
    Path("game_objects/projectile.py"),
    Path("game_objects/projectile_factory.py"),
]


@pytest.mark.parametrize("module", COMBAT_MODULES, ids=str)
def test_combat_is_independent_of_scenes_devices_and_tanks(module):
    forbidden = (
        "scenes",
        "input_system.devices",
        "input_system.input_sources",
        "input_system.input_system",
        "game_objects.tank",
        "game_objects.tank_factory",
        "effects",
    )
    assert forbidden_imports(module, forbidden) == []


@pytest.mark.parametrize("module", modules_in("physics"), ids=str)
def test_physics_knows_nothing_about_combat(module):
    forbidden = ("combat", "components.health_component", "components.projectile_component", "game_objects.projectile")
    assert forbidden_imports(module, forbidden) == []


def test_damage_reception_does_not_know_about_projectiles():
    forbidden = ("combat", "game_objects.projectile", "components.projectile_component")
    assert forbidden_imports(Path("components/health_component.py"), forbidden) == []


def uses_pygame_mixer(path):
    """True if the code (not just a comment or docstring) refers to ``pygame.mixer``."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    return any(
        isinstance(node, ast.Attribute) and ast.unparse(node).startswith("pygame.mixer") for node in ast.walk(tree)
    )


def test_only_the_audio_mixer_and_the_resource_loader_touch_pygames_mixer():
    # Everyone else asks the AudioMixer for sounds, by id.
    users = {str(path.relative_to(SOURCE_ROOT)) for path in SOURCE_ROOT.rglob("*.py") if uses_pygame_mixer(path)}
    assert users <= {"audio/audio_mixer.py", "resources/resource_manager.py", "main.py"}


@pytest.mark.parametrize(
    "module",
    [
        "game_objects/tank.py",
        "game_objects/projectile.py",
        "components/weapon_component.py",
        "components/projectile_component.py",
        "components/destructible_component.py",
    ],
)
def test_gameplay_objects_do_not_depend_on_audio_or_effect_details(module):
    forbidden = ("audio.mute_hotkey", "effects.combat_effects", "pygame.mixer")
    assert forbidden_imports(Path(module), forbidden) == []


@pytest.mark.parametrize("module", modules_in("rounds"), ids=str)
def test_round_rules_know_only_player_ids_not_tanks_physics_or_drawing(module):
    forbidden = (
        "pygame",
        "game_objects",
        "components",
        "physics",
        "scenes",
        "ui",
        "audio",
        "effects",
        "battle",
        "arena",
        "bonuses",
        "input_system",
    )
    assert forbidden_imports(module, forbidden) == []


@pytest.mark.parametrize("module", modules_in("battle"), ids=str)
def test_the_battlefield_resets_the_world_without_knowing_match_rules_or_scenes(module):
    # It plays the RoundStage role by shape (a Protocol), so it needs no import of the rounds package.
    assert forbidden_imports(module, ("rounds", "scenes", "ui.round_result_banner")) == []


@pytest.mark.parametrize("module", ["scenes/battle_scene.py", "scenes/battle_states.py"])
def test_the_battle_scene_and_its_states_orchestrate_but_hold_no_gameplay(module):
    forbidden = ("game_objects", "components", "physics", "bonuses", "effects", "arena.arena", "combat")
    assert forbidden_imports(Path(module), forbidden) == []


@pytest.mark.parametrize("module", modules_in("state_machines"), ids=str)
def test_the_state_machinery_is_generic(module):
    forbidden = ("scenes", "rounds", "battle", "game_objects", "components", "input_system", "audio", "ui")
    assert forbidden_imports(module, forbidden) == []


def test_health_knows_nothing_about_its_bar_or_rounds():
    forbidden = ("components.health_bar_component", "rounds", "ui")
    assert forbidden_imports(Path("components/health_component.py"), forbidden) == []


@pytest.mark.parametrize("module", modules_in("status"), ids=str)
def test_status_effects_are_plain_data_without_pygame_or_bonus_knowledge(module):
    assert forbidden_imports(module, ("pygame", "bonuses", "components", "game_objects")) == []


@pytest.mark.parametrize(
    "module",
    [
        Path("components/health_component.py"),
        Path("components/tank_movement_component.py"),
        Path("components/status_effects_component.py"),
        *modules_in("physics"),
    ],
    ids=str,
)
def test_health_movement_and_physics_know_nothing_about_bonuses(module):
    assert forbidden_imports(module, ("bonuses", "components.bonus_component")) == []


@pytest.mark.parametrize("module", modules_in("bonuses"), ids=str)
def test_bonuses_do_not_reach_into_tanks_scenes_or_devices(module):
    forbidden = ("game_objects.tank", "scenes", "input_system", "audio", "components.tank_movement_component")
    assert forbidden_imports(module, forbidden) == []


@pytest.mark.parametrize("module", modules_in("arena"), ids=str)
def test_the_arena_builds_the_world_without_knowing_scenes_tanks_rounds_input_or_audio(module):
    forbidden = (
        "scenes",
        "game_objects.tank",
        "game_objects.tank_factory",
        "rounds",
        "input_system",
        "audio",
        "bonuses",
        "effects",
    )
    assert forbidden_imports(module, forbidden) == []


@pytest.mark.parametrize("module", ["arena/level_definition.py", "arena/wall_geometry.py", "arena/obstacle_kind.py"])
def test_level_data_and_wall_geometry_need_no_physics_objects_or_assets(module):
    forbidden = ("physics", "components", "game_objects", "resources.resource_manager", "pygame.mask", "pygame.draw")
    assert forbidden_imports(Path(module), forbidden) == []


@pytest.mark.parametrize("module", modules_in("physics"), ids=str)
def test_physics_knows_nothing_about_arenas_or_levels(module):
    assert forbidden_imports(module, ("arena",)) == []


def test_depth_sorting_reads_positions_and_colliders_only():
    forbidden = ("arena", "scenes", "physics.physics_system", "pygame")
    assert forbidden_imports(Path("game_objects/draw_order.py"), forbidden) == []


# --- UI: displays and requests, never owns gameplay -------------------------------------

UI_MODULES = modules_in("ui")


@pytest.mark.parametrize("module", UI_MODULES, ids=str)
def test_the_ui_never_reaches_into_gameplay_objects_rules_or_scenes(module):
    # The HUD reads ``battle.player_status`` snapshots; nothing in ui/ may
    # import the objects, components or systems those values come from.
    forbidden = (
        "game_objects",
        "components",
        "physics",
        "bonuses",
        "combat",
        "arena",
        "effects",
        "battle.battlefield",
        "rounds.match_manager",
        "rounds.round_lifecycle",
        "scenes",
        "audio",
    )
    assert forbidden_imports(module, forbidden) == []


@pytest.mark.parametrize("module", ["ui/menu.py", "ui/menu_input.py"])
def test_menu_logic_and_input_translation_are_pure(module):
    # No drawing and no devices: navigation rules are tested with plain calls.
    forbidden = ("pygame", "input_system.devices", "input_system.input_sources", "input_system.input_system")
    assert forbidden_imports(Path(module), forbidden) == []


@pytest.mark.parametrize(
    "module", ["ui/menu.py", "ui/menu_input.py", "ui/menu_view.py", "ui/hud.py", "ui/main_menu.py", "ui/pause_menu.py"]
)
def test_ui_components_never_read_raw_keys_or_joysticks(module):
    tree = ast.parse((SOURCE_ROOT / module).read_text(encoding="utf-8"))
    raw_input = ("pygame.key", "pygame.joystick", "pygame.event")
    used = [ast.unparse(node) for node in ast.walk(tree) if isinstance(node, ast.Attribute)]
    assert not [name for name in used if name.startswith(raw_input)]


def test_the_player_status_read_model_holds_only_plain_values():
    # The HUD gets numbers and frozen effect timers, never a way back to the tank.
    field_types = set(get_type_hints(PlayerStatus).values())

    assert field_types <= {int, float, bool, Tuple[StatusEffectTimer, ...]}
