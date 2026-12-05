"""Typed, immutable game settings.

The dataclasses below are the *schema* of ``config/settings.json``:

* field names are the JSON keys,
* type hints are the expected JSON types,
* defaults are used when a key is omitted from the file,
* ``bounded(...)`` metadata declares the valid range (for a tuple: the
  valid number of items),
* an Enum type means the JSON holds the member *name* (e.g. ``"BLUE_TANK"``),
* ``__post_init__`` holds rules that span several fields (e.g. unique ids).

The loader reads this schema instead of hard-coding one ``if`` per setting,
so adding a setting means adding one line here and nothing else.
Instances are frozen: settings are read once at startup and must not be
mutated by gameplay code behind other systems' backs.
"""

from dataclasses import dataclass, field
from typing import Tuple

import strings
from resources.asset_catalog import SpriteId
from settings.input_settings import InputSettings
from settings.schema import bounded

# Smallest window the UI is designed to fit into.
MIN_WINDOW_WIDTH = 640
MIN_WINDOW_HEIGHT = 360

# Above this, the frame cap no longer protects the CPU in any meaningful way.
MAX_FPS = 240

# Faster steps than this are a blur rather than a readable animation.
MIN_ANIMATION_STEP_INTERVAL = 0.05

# Tanks Arena is a two-player game.
PLAYER_COUNT = 2

# Directions are compass-style degrees: 0 = up, 90 = right, clockwise.
FULL_TURN_DEGREES = 360.0
DIRECTION_UP = 0.0
DIRECTION_RIGHT = 90.0
DIRECTION_LEFT = 270.0

# Sprite scale limits: below this a tank is invisible; above, it fills the arena.
MIN_SPRITE_SCALE = 0.05
MAX_SPRITE_SCALE = 4.0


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
class PositionSettings:
    """A point in world coordinates (pixels; origin at the top-left, y grows downward)."""

    x: float = bounded(0.0, minimum=0.0)
    y: float = bounded(0.0, minimum=0.0)


@dataclass(frozen=True)
class TankSettings:
    """Parameters shared by every tank, whoever controls it."""

    # Uniform scale applied to the tank sprite (the source art is 256x256 px).
    scale: float = bounded(0.35, minimum=MIN_SPRITE_SCALE, maximum=MAX_SPRITE_SCALE)


@dataclass(frozen=True)
class PlayerSettings:
    """Everything that differs between players. The Tank class itself stays player-agnostic."""

    player_id: int = bounded(1, minimum=1)
    tank_sprite: SpriteId = SpriteId.BLUE_TANK
    spawn_position: PositionSettings = field(default_factory=PositionSettings)
    # Degrees clockwise from "up"; the tank sprites are drawn facing up.
    initial_direction_degrees: float = bounded(DIRECTION_UP, minimum=0.0, maximum=FULL_TURN_DEGREES)


DEFAULT_PLAYERS = (
    PlayerSettings(
        player_id=1,
        tank_sprite=SpriteId.BLUE_TANK,
        spawn_position=PositionSettings(x=160.0, y=360.0),
        initial_direction_degrees=DIRECTION_RIGHT,
    ),
    PlayerSettings(
        player_id=2,
        tank_sprite=SpriteId.RED_TANK,
        spawn_position=PositionSettings(x=1120.0, y=360.0),
        initial_direction_degrees=DIRECTION_LEFT,
    ),
)


@dataclass(frozen=True)
class BattleSettings:
    """Setup of a battle: shared tank parameters and one entry per player."""

    tank: TankSettings = field(default_factory=TankSettings)
    players: Tuple[PlayerSettings, ...] = bounded(DEFAULT_PLAYERS, minimum=PLAYER_COUNT, maximum=PLAYER_COUNT)

    def __post_init__(self) -> None:
        player_ids = [player.player_id for player in self.players]
        if len(player_ids) != len(set(player_ids)):
            raise ValueError(strings.SETTINGS_DUPLICATE_PLAYER_IDS.format(player_ids=player_ids))


@dataclass(frozen=True)
class GameSettings:
    """Root of the settings tree; each field is one section of the JSON file."""

    display: DisplaySettings = field(default_factory=DisplaySettings)
    loading: LoadingSettings = field(default_factory=LoadingSettings)
    battle: BattleSettings = field(default_factory=BattleSettings)
    input: InputSettings = field(default_factory=InputSettings)

    def __post_init__(self) -> None:
        # Every tank needs someone to drive it: each battle player must have
        # an input configuration with the same player id.
        configured_ids = {player.player_id for player in self.input.players}
        missing_ids = [player.player_id for player in self.battle.players if player.player_id not in configured_ids]
        if missing_ids:
            raise ValueError(strings.INPUT_PLAYERS_MISSING.format(player_ids=missing_ids))
