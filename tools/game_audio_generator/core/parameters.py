"""Declarative parameter definitions with validation."""
from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from core.exceptions import ParameterError

Value = float | int | str


@dataclass(frozen=True)
class Parameter:
    """One configurable value. The type of ``default`` defines the accepted type."""

    name: str
    default: Value
    minimum: float | None = None
    maximum: float | None = None
    choices: tuple[str, ...] = ()
    help: str = ""

    def validate(self, value: Any) -> Value:
        """Return ``value`` converted to the parameter type, or raise ParameterError.

        Strings are accepted for numeric parameters so that CLI input works.
        """
        if isinstance(self.default, str):
            if not isinstance(value, str):
                raise ParameterError(f"'{self.name}' must be a string, got {value!r}")
            if self.choices and value not in self.choices:
                raise ParameterError(f"'{self.name}' must be one of {list(self.choices)}, got {value!r}")
            return value
        if isinstance(value, bool):
            raise ParameterError(f"'{self.name}' must be a number, got a bool")
        try:
            number = float(value)
        except (TypeError, ValueError) as error:
            raise ParameterError(f"'{self.name}' must be a number, got {value!r}") from error
        if not math.isfinite(number):
            raise ParameterError(f"'{self.name}' must be finite")
        if self.minimum is not None and number < self.minimum:
            raise ParameterError(f"'{self.name}' must be >= {self.minimum}, got {number}")
        if self.maximum is not None and number > self.maximum:
            raise ParameterError(f"'{self.name}' must be <= {self.maximum}, got {number}")
        if isinstance(self.default, int):
            if not number.is_integer():
                raise ParameterError(f"'{self.name}' must be a whole number, got {value!r}")
            return int(number)
        return number

    def describe(self) -> str:
        if self.choices:
            limits = "|".join(self.choices)
        else:
            limits = f"{self.minimum}..{self.maximum}"
        return f"{self.name} (default {self.default}, {limits}) {self.help}".rstrip()


def resolve_parameters(specs: tuple[Parameter, ...], overrides: Mapping[str, Any]) -> dict[str, Value]:
    """Merge ``overrides`` into the defaults and validate every value."""
    by_name = {spec.name: spec for spec in specs}
    unknown = sorted(set(overrides) - set(by_name))
    if unknown:
        raise ParameterError(f"Unknown parameter(s) {unknown}. Supported: {sorted(by_name)}")
    return {name: spec.validate(overrides.get(name, spec.default)) for name, spec in by_name.items()}
