"""Game configuration: typed settings schema and its validating JSON loader."""

from settings.game_settings import (
    BattleSettings,
    DisplaySettings,
    GameSettings,
    LoadingSettings,
    PlayerSettings,
    PositionSettings,
    TankSettings,
)
from settings.settings_loader import SettingsError, load_settings

__all__ = [
    "BattleSettings",
    "DisplaySettings",
    "GameSettings",
    "LoadingSettings",
    "PlayerSettings",
    "PositionSettings",
    "SettingsError",
    "TankSettings",
    "load_settings",
]
