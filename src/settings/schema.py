"""Helpers for declaring settings fields with validation metadata.

Kept separate from the schema modules so every settings module (game,
input, ...) can use them without importing one another.
"""

from dataclasses import field
from typing import Any, Optional

MINIMUM_METADATA_KEY = "minimum"
MAXIMUM_METADATA_KEY = "maximum"


def bounded(default: Any, *, minimum: Optional[float] = None, maximum: Optional[float] = None) -> Any:
    """Declare a setting with a default value and an inclusive valid range.

    For a number the range limits its value; for a tuple, its item count.
    """
    return field(
        default=default,
        metadata={MINIMUM_METADATA_KEY: minimum, MAXIMUM_METADATA_KEY: maximum},
    )


def required(*, minimum: Optional[float] = None, maximum: Optional[float] = None) -> Any:
    """Declare a setting that must appear in the file, with an optional inclusive valid range."""
    return field(metadata={MINIMUM_METADATA_KEY: minimum, MAXIMUM_METADATA_KEY: maximum})
