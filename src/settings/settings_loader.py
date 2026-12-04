"""Load ``config/settings.json`` into validated ``GameSettings``.

Validation policy:

* A missing key falls back to the dataclass default (reasonable defaults).
* An unknown key is an error: it is almost always a typo, and silently
  ignoring ``"widht": 1920`` would leave the player wondering why nothing changed.
* A wrong type or an out-of-range value is an error that names the exact setting.

All problems surface as ``SettingsError`` at startup, before any window opens,
so a broken config fails fast with a clear message instead of misbehaving later.
"""

import json
from dataclasses import Field, fields, is_dataclass
from pathlib import Path
from typing import Any, Mapping, Type, TypeVar, get_type_hints

import strings
from settings.game_settings import MAXIMUM_METADATA_KEY, MINIMUM_METADATA_KEY, GameSettings

SettingsSection = TypeVar("SettingsSection")

LOCATION_SEPARATOR = "."


class SettingsError(Exception):
    """Raised when the settings file is missing, malformed or invalid."""


def load_settings(path: Path) -> GameSettings:
    """Read, parse and validate the settings file at ``path``."""
    raw_settings = _read_json(path)
    return _build_section(GameSettings, raw_settings, location="")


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

    # get_type_hints resolves annotations into real types, which works even if
    # the schema module later adopts ``from __future__ import annotations``.
    type_hints = get_type_hints(section_type)
    provided_values = {
        name: _build_value(type_hints[name], schema[name], value, _join(location, name))
        for name, value in raw.items()
    }
    # Keys absent from the file are simply not passed, so the dataclass
    # applies its own defaults: the schema stays the single source of truth.
    return section_type(**provided_values)


def _build_value(expected_type: type, setting: Field, value: Any, location: str) -> Any:
    if is_dataclass(expected_type):
        return _build_section(expected_type, value, location)

    validated = _validate_type(expected_type, value, location)
    _validate_bounds(setting, validated, location)
    return validated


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


def _validate_bounds(setting: Field, value: Any, location: str) -> None:
    minimum = setting.metadata.get(MINIMUM_METADATA_KEY)
    maximum = setting.metadata.get(MAXIMUM_METADATA_KEY)

    if minimum is not None and value < minimum:
        raise SettingsError(strings.SETTINGS_BELOW_MINIMUM.format(location=location, minimum=minimum, value=value))
    if maximum is not None and value > maximum:
        raise SettingsError(strings.SETTINGS_ABOVE_MAXIMUM.format(location=location, maximum=maximum, value=value))


def _join(parent: str, key: str) -> str:
    return f"{parent}{LOCATION_SEPARATOR}{key}" if parent else key


def _display(location: str) -> str:
    return location or strings.SETTINGS_ROOT_LOCATION
