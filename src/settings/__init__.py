"""Game configuration: typed settings schema and its validating JSON loader."""

from settings.game_settings import DisplaySettings, GameSettings
from settings.settings_loader import SettingsError, load_settings

__all__ = ["DisplaySettings", "GameSettings", "SettingsError", "load_settings"]
