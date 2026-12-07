"""Game configuration: typed settings schema and its validating JSON loader."""

from settings.game_settings import (
    BattleSettings,
    DisplaySettings,
    GameSettings,
    LoadingSettings,
    PlayerSettings,
)
from settings.arena_settings import ArenaSettings, ObstacleSettings
from settings.audio_settings import AudioSettings
from settings.bonus_settings import (
    BonusSettings,
    HealthBonusSettings,
    ShieldBonusSettings,
    SpeedBonusSettings,
    WeaponBonusSettings,
)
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
from settings.round_settings import MatchSettings, RoundSettings
from settings.tank_settings import (
    DustSettings,
    EngineSoundSettings,
    HealthBarSettings,
    TankMovementSettings,
    TankSettings,
    TrackMarkSettings,
)
from settings.ui_settings import HudSettings, MenuSettings, UiSettings
from settings.settings_loader import SettingsError, load_settings

__all__ = [
    "AmmunitionSettings",
    "ArenaSettings",
    "ObstacleSettings",
    "AudioSettings",
    "BonusSettings",
    "HealthBonusSettings",
    "ShieldBonusSettings",
    "SpeedBonusSettings",
    "WeaponBonusSettings",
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
    "HealthBarSettings",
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
    "MatchSettings",
    "PlayerSettings",
    "RoundSettings",
    "SettingsError",
    "TankSettings",
    "HudSettings",
    "MenuSettings",
    "UiSettings",
    "load_settings",
]
