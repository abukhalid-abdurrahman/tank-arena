"""Typed, immutable game settings.

The dataclasses below are the *schema* of ``config/settings.json``:

* field names are the JSON keys,
* type hints are the expected JSON types,
* defaults are used when a key is omitted from the file,
* ``bounded(...)`` metadata declares the valid range.

The loader reads this schema instead of hard-coding one ``if`` per setting,
so adding a setting means adding one line here and nothing else.
Instances are frozen: settings are read once at startup and must not be
mutated by gameplay code behind other systems' backs.
"""

from dataclasses import dataclass, field
from typing import Any, Optional

MINIMUM_METADATA_KEY = "minimum"
MAXIMUM_METADATA_KEY = "maximum"

# Smallest window the UI is designed to fit into.
MIN_WINDOW_WIDTH = 640
MIN_WINDOW_HEIGHT = 360

# Above this, the frame cap no longer protects the CPU in any meaningful way.
MAX_FPS = 240

# Faster steps than this are a blur rather than a readable animation.
MIN_ANIMATION_STEP_INTERVAL = 0.05


def bounded(default: Any, *, minimum: Optional[float] = None, maximum: Optional[float] = None) -> Any:
    """Declare a numeric setting with a default value and an inclusive valid range."""
    return field(
        default=default,
        metadata={MINIMUM_METADATA_KEY: minimum, MAXIMUM_METADATA_KEY: maximum},
    )


@dataclass(frozen=True)
class DisplaySettings:
    """Window resolution and frame-rate cap."""

    width: int = bounded(1280, minimum=MIN_WINDOW_WIDTH)
    height: int = bounded(720, minimum=MIN_WINDOW_HEIGHT)
    fps: int = bounded(60, minimum=1, maximum=MAX_FPS)


@dataclass(frozen=True)
class LoadingSettings:
    """Loading screen timing, in seconds."""

    # The screen stays visible at least this long so the player can recognize
    # it; it never delays the loading work itself.
    min_loading_duration: float = bounded(1.0, minimum=0.0)
    # Time between "Loading." -> "Loading.." -> "Loading..." steps.
    dots_step_interval: float = bounded(0.4, minimum=MIN_ANIMATION_STEP_INTERVAL)


@dataclass(frozen=True)
class GameSettings:
    """Root of the settings tree; each field is one section of the JSON file."""

    display: DisplaySettings = field(default_factory=DisplaySettings)
    loading: LoadingSettings = field(default_factory=LoadingSettings)
