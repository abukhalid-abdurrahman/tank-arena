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
from settings.arena_settings import ArenaSettings
from settings.audio_settings import AudioSettings
from settings.bonus_settings import BonusSettings
from settings.combat_settings import CombatEffectsSettings
from settings.input_settings import InputSettings
from settings.physics_settings import PhysicsSettings
from settings.round_settings import MatchSettings, RoundSettings
from settings.schema import bounded
from settings.tank_settings import TankSettings
from settings.ui_settings import UiSettings

# Smallest window the UI is designed to fit into.
MIN_WINDOW_WIDTH = 640
# The menus are laid out in fixed pixels: the main menu's settings page
# needs ~476 px from the logo down to the hint, the pause menu frame 460 px.
# A shorter window would cut them off, so it is rejected when loaded.
MIN_WINDOW_HEIGHT = 480

# Above this, the frame cap no longer protects the CPU in any meaningful way.
MAX_FPS = 240

# Faster steps than this are a blur rather than a readable animation.
MIN_ANIMATION_STEP_INTERVAL = 0.05

# Tanks Arena is a two-player game.
PLAYER_COUNT = 2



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
class PlayerSettings:
    """Everything that differs between players. The Tank class itself stays player-agnostic.

    Where a player's tank starts is not here: spawn points belong to the
    level being played (``config/levels``), so each arena places its tanks.
    """

    player_id: int = bounded(1, minimum=1)
    tank_sprite: SpriteId = SpriteId.BLUE_TANK


DEFAULT_PLAYERS = (
    PlayerSettings(player_id=1, tank_sprite=SpriteId.BLUE_TANK),
    PlayerSettings(player_id=2, tank_sprite=SpriteId.RED_TANK),
)


@dataclass(frozen=True)
class BattleSettings:
    """Setup of a battle: arena, physics, tanks, combat effects, match and rounds, bonuses and one entry per player."""

    arena: ArenaSettings = field(default_factory=ArenaSettings)
    physics: PhysicsSettings = field(default_factory=PhysicsSettings)
    tank: TankSettings = field(default_factory=TankSettings)
    effects: CombatEffectsSettings = field(default_factory=CombatEffectsSettings)
    match: MatchSettings = field(default_factory=MatchSettings)
    rounds: RoundSettings = field(default_factory=RoundSettings)
    bonuses: BonusSettings = field(default_factory=BonusSettings)
    players: Tuple[PlayerSettings, ...] = bounded(DEFAULT_PLAYERS, minimum=PLAYER_COUNT, maximum=PLAYER_COUNT)

    def __post_init__(self) -> None:
        player_ids = [player.player_id for player in self.players]
        if len(player_ids) != len(set(player_ids)):
            raise ValueError(strings.SETTINGS_DUPLICATE_PLAYER_IDS.format(player_ids=player_ids))
        # Equal is allowed so tests (or an impatient designer) can set both to zero.
        if self.match.start_countdown < self.rounds.countdown_duration:
            raise ValueError(
                strings.SETTINGS_START_COUNTDOWN_TOO_SHORT.format(
                    start_countdown=self.match.start_countdown, countdown=self.rounds.countdown_duration
                )
            )


@dataclass(frozen=True)
class GameSettings:
    """Root of the settings tree; each field is one section of the JSON file."""

    display: DisplaySettings = field(default_factory=DisplaySettings)
    loading: LoadingSettings = field(default_factory=LoadingSettings)
    battle: BattleSettings = field(default_factory=BattleSettings)
    input: InputSettings = field(default_factory=InputSettings)
    audio: AudioSettings = field(default_factory=AudioSettings)
    ui: UiSettings = field(default_factory=UiSettings)

    def __post_init__(self) -> None:
        # Every tank needs someone to drive it: each battle player must have
        # an input configuration with the same player id.
        configured_ids = {player.player_id for player in self.input.players}
        missing_ids = [player.player_id for player in self.battle.players if player.player_id not in configured_ids]
        if missing_ids:
            raise ValueError(strings.INPUT_PLAYERS_MISSING.format(player_ids=missing_ids))
        self._reject_mute_key_used_by_a_player()
        self._reject_hud_wider_than_the_window()

    def _reject_hud_wider_than_the_window(self) -> None:
        # The HUD panels are pinned to the screen edges and the center. On a
        # narrower window they would overlap and hide each other, so the
        # combination is refused here instead of producing an unreadable HUD.
        hud_width = self.ui.hud.strip_width
        if hud_width > self.display.width:
            raise ValueError(strings.SETTINGS_HUD_TOO_WIDE.format(hud_width=hud_width, width=self.display.width))

    def _reject_mute_key_used_by_a_player(self) -> None:
        # Pressing a player's key must never also mute the game.
        mute_key = self.audio.mute_key.lower()
        for player in self.input.players:
            for binding in player.keyboard:
                if mute_key in (key.lower() for key in (*binding.positive, *binding.negative)):
                    raise ValueError(
                        strings.AUDIO_MUTE_KEY_TAKEN.format(key_name=self.audio.mute_key, player_id=player.player_id)
                    )
