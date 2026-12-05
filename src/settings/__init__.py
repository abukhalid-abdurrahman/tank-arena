"""Game configuration: typed settings schema and its validating JSON loader."""

from settings.game_settings import (
    BattleSettings,
    DisplaySettings,
    GameSettings,
    LoadingSettings,
    PlayerSettings,
    PositionSettings,
)
from settings.audio_settings import AudioSettings
from settings.combat_settings import (
    AmmunitionSettings,
    CombatEffectsSettings,
    EffectSettings,
    EffectBurstSettings,
    ProjectileSettings,
    WeaponSettings,
)
from settings.input_settings import (
    ControllerBindingSettings,
    ControllerResponseSettings,
    InputDeviceType,
    InputSettings,
    KeyBindingSettings,
    PlayerInputSettings,
)
from settings.physics_settings import ColliderSettings, OffsetSettings, PhysicsSettings
from settings.tank_settings import (
    DustSettings,
    EngineSoundSettings,
    TankMovementSettings,
    TankSettings,
    TrackMarkSettings,
)
from settings.settings_loader import SettingsError, load_settings

__all__ = [
    "AmmunitionSettings",
    "AudioSettings",
    "CombatEffectsSettings",
    "EffectSettings",
    "EffectBurstSettings",
    "ProjectileSettings",
    "WeaponSettings",
    "BattleSettings",
    "ColliderSettings",
    "ControllerBindingSettings",
    "DustSettings",
    "EngineSoundSettings",
    "OffsetSettings",
    "PhysicsSettings",
    "TankMovementSettings",
    "TrackMarkSettings",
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
