"""Architecture guards: dependency rules between layers, checked by reading each module's imports.

These tests protect the boundaries the design relies on. For example,
the physics package stays generic: if someone makes it import Tank, a
test fails instead of the coupling quietly spreading.
"""

import ast
from pathlib import Path

import pytest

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
