"""Load ``config/settings.json`` into validated ``GameSettings``.

Validation policy:

* A missing key falls back to the dataclass default (reasonable defaults).
  A field declared without a default is required, and leaving it out is an error.
* An unknown key is an error: it is almost always a typo, and silently
  ignoring ``"widht": 1920`` would leave the player wondering why nothing changed.
* A wrong type or an out-of-range value is an error that names the exact setting.

All problems surface as ``SettingsError`` at startup, before any window opens,
so a broken config fails fast with a clear message instead of misbehaving later.
"""

import json
from dataclasses import MISSING, Field, fields, is_dataclass
from enum import Enum
from pathlib import Path
from typing import Any, Mapping, Tuple, Type, TypeVar, get_args, get_origin, get_type_hints

import strings
from settings.game_settings import GameSettings
from settings.schema import MAXIMUM_METADATA_KEY, MINIMUM_METADATA_KEY

SettingsSection = TypeVar("SettingsSection")

LOCATION_SEPARATOR = "."

NO_BOUNDS: Mapping[str, Any] = {}


class SettingsError(Exception):
    """Raised when the settings file is missing, malformed or invalid."""


def load_settings(path: Path) -> GameSettings:
    """Read, parse and validate the settings file at ``path``."""
    return load_section(path, GameSettings)


def load_section(path: Path, section_type: Type[SettingsSection]) -> SettingsSection:
    """Read any JSON file described by a settings-style dataclass schema (e.g. a level file).

    The same validation rules apply as for ``settings.json``: unknown keys,
    wrong types and out-of-range values are errors that name the exact
    entry, and defaults fill in what is left out.
    """
    return _build_section(section_type, _read_json(path), location="")


def _read_json(path: Path) -> Any:
    try:
        with path.open(encoding="utf-8") as settings_file:
            return json.load(settings_file)
    except FileNotFoundError as error:
        raise SettingsError(strings.SETTINGS_FILE_NOT_FOUND.format(path=path)) from error
    except json.JSONDecodeError as error:
        raise SettingsError(
            strings.SETTINGS_INVALID_JSON.format(
                path=path, line=error.lineno, column=error.colno, reason=error.msg
            )
        ) from error


def _build_section(section_type: Type[SettingsSection], raw: Any, location: str) -> SettingsSection:
    """Build one settings dataclass from a JSON object, recursing into nested sections."""
    if not isinstance(raw, Mapping):
        raise SettingsError(strings.SETTINGS_NOT_AN_OBJECT.format(location=_display(location)))

    schema = {setting.name: setting for setting in fields(section_type)}
    unknown_keys = sorted(set(raw) - set(schema))
    if unknown_keys:
        raise SettingsError(
            strings.SETTINGS_UNKNOWN_KEYS.format(location=_display(location), keys=", ".join(unknown_keys))
        )
    missing_keys = [name for name, setting in schema.items() if _is_required(setting) and name not in raw]
    if missing_keys:
        raise SettingsError(
            strings.SETTINGS_MISSING_KEYS.format(location=_display(location), keys=", ".join(missing_keys))
        )

    # get_type_hints resolves annotations into real types, which works even if
    # the schema module later adopts ``from __future__ import annotations``.
    type_hints = get_type_hints(section_type)
    provided_values = {
        name: _build_value(type_hints[name], schema[name].metadata, value, _join(location, name))
        for name, value in raw.items()
    }
    # Keys absent from the file are simply not passed, so the dataclass
    # applies its own defaults: the schema stays the single source of truth.
    try:
        return section_type(**provided_values)
    except ValueError as error:
        # Rules spanning several fields live in the dataclass's __post_init__.
        raise SettingsError(
            strings.SETTINGS_SECTION_INVALID.format(location=_display(location), reason=error)
        ) from error


def _is_required(setting: Field) -> bool:
    return setting.default is MISSING and setting.default_factory is MISSING  # type: ignore[misc]


def _build_value(expected_type: Any, bounds: Mapping[str, Any], value: Any, location: str) -> Any:
    if is_dataclass(expected_type):
        validated = _build_section(expected_type, value, location)
    elif get_origin(expected_type) is tuple:
        validated = _build_tuple(expected_type, value, location)
    elif isinstance(expected_type, type) and issubclass(expected_type, Enum):
        validated = _build_enum(expected_type, value, location)
    else:
        validated = _validate_type(expected_type, value, location)
    _validate_bounds(bounds, validated, location)
    return validated


def _build_tuple(expected_type: Any, value: Any, location: str) -> Tuple[Any, ...]:
    """Build a ``Tuple[ItemType, ...]`` setting from a JSON array, validating every item."""
    if not isinstance(value, list):
        raise SettingsError(
            strings.SETTINGS_WRONG_TYPE.format(location=location, expected="list", actual=type(value).__name__)
        )
    item_type = get_args(expected_type)[0]
    # Each item is validated by type only; the setting's own bounds apply to the item count.
    return tuple(
        _build_value(item_type, NO_BOUNDS, item, f"{location}[{index}]") for index, item in enumerate(value)
    )


def _build_enum(enum_type: Type[Enum], value: Any, location: str) -> Enum:
    """Map a JSON string to an enum member by its name, e.g. "BLUE_TANK" -> SpriteId.BLUE_TANK."""
    if isinstance(value, str) and value in enum_type.__members__:
        return enum_type[value]
    raise SettingsError(
        strings.SETTINGS_UNKNOWN_NAME.format(
            location=location, allowed=", ".join(enum_type.__members__), value=value
        )
    )


def _validate_type(expected_type: type, value: Any, location: str) -> Any:
    # bool is a subclass of int in Python, but ``"fps": true`` is clearly a mistake.
    is_bool_mismatch = isinstance(value, bool) and expected_type is not bool
    # JSON has a single number type, so an integer is acceptable where a float is expected.
    is_int_for_float = expected_type is float and isinstance(value, int)

    if is_bool_mismatch or not (isinstance(value, expected_type) or is_int_for_float):
        raise SettingsError(
            strings.SETTINGS_WRONG_TYPE.format(
                location=location, expected=expected_type.__name__, actual=type(value).__name__
            )
        )
    return float(value) if is_int_for_float else value


def _validate_bounds(bounds: Mapping[str, Any], value: Any, location: str) -> None:
    minimum = bounds.get(MINIMUM_METADATA_KEY)
    maximum = bounds.get(MAXIMUM_METADATA_KEY)
    if minimum is None and maximum is None:
        return

    # For a tuple the bounds limit how many items it holds; for a number, its value.
    is_sequence = isinstance(value, tuple)
    measured = len(value) if is_sequence else value
    below_template = strings.SETTINGS_FEWER_ITEMS if is_sequence else strings.SETTINGS_BELOW_MINIMUM
    above_template = strings.SETTINGS_MORE_ITEMS if is_sequence else strings.SETTINGS_ABOVE_MAXIMUM

    if minimum is not None and measured < minimum:
        raise SettingsError(below_template.format(location=location, minimum=minimum, value=measured))
    if maximum is not None and measured > maximum:
        raise SettingsError(above_template.format(location=location, maximum=maximum, value=measured))


def _join(parent: str, key: str) -> str:
    return f"{parent}{LOCATION_SEPARATOR}{key}" if parent else key


def _display(location: str) -> str:
    return location or strings.SETTINGS_ROOT_LOCATION
