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
from settings.input_settings import (
    ControllerBindingSettings,
    ControllerResponseSettings,
    InputDeviceType,
    InputSettings,
    KeyBindingSettings,
    PlayerInputSettings,
)
from settings.settings_loader import SettingsError, load_settings

__all__ = [
    "BattleSettings",
    "ControllerBindingSettings",
    "ControllerResponseSettings",
    "InputDeviceType",
    "InputSettings",
    "KeyBindingSettings",
    "PlayerInputSettings",
    "DisplaySettings",
    "GameSettings",
    "LoadingSettings",
    "PlayerSettings",
    "PositionSettings",
    "SettingsError",
    "TankSettings",
    "load_settings",
]
