"""Declarative catalog of every game asset.

Each enum member is an asset *identifier* and its value is the file path
relative to ``assets/``. Game code asks for ``SpriteId.RED_TANK``, never for
``"sprites/red_tank.png"``: a typo becomes an AttributeError at import time
instead of a missing-file crash in the middle of a round, and renaming a file
touches exactly one line.

One enum per asset directory keeps the catalog aligned with the folder layout
and lets the type checker tell an image from a sound.
"""

from enum import Enum
from typing import Tuple, Type, Union


class ImageId(Enum):
    """Full-screen backgrounds and logos."""

    LOADING_SCREEN = "images/loading_screen.png"
    LOGO = "images/logo.png"
    MAIN_MENU = "images/main_menu.png"
    PAUSE_MENU = "images/pause_menu.png"
    ROUND_RESULT = "images/round_result.png"


class SpriteId(Enum):
    """Single-frame in-game objects and tiles."""

    BLUE_TANK = "sprites/blue_tank.png"
    RED_TANK = "sprites/red_tank.png"
    SHELL = "sprites/shell.png"
    TANK_TRACK = "sprites/tank_track.png"
    GRASS = "sprites/grass.jpg"
    STONE_WALL_TILESET = "sprites/stone_wall_tileset.png"
    CRATE = "sprites/crate.png"
    OIL_BARREL = "sprites/oil_barrel.png"
    THREE_ROCKS = "sprites/three_rocks.png"
    HEALTH_BONUS = "sprites/health_bonus.png"
    SPEED_BOOST_BONUS = "sprites/speed_boost_bonus.png"
    DEFENSIVE_SHIELD_BONUS = "sprites/defensive_shield_bonus.png"
    WEAPON_UPGRADE_BONUS = "sprites/weapon_upgrade_bonus.png"


class AnimationSheetId(Enum):
    """Sprite sheets; slicing them into frames belongs to the animation system."""

    BULLET_IMPACT = "animations/bullet_impact.png"
    EXPLOSION = "animations/explosion.png"
    MUZZLE = "animations/muzzle.png"
    SMOKE_CLOUD = "animations/smoke_cloud.png"


class SoundId(Enum):
    """Short sound effects, fully decoded into memory for instant playback."""

    BONUS_PICKUP = "sounds/bonus_pickup.wav"
    BUTTON_SELECTION = "sounds/button_selection.wav"
    DEFEAT = "sounds/defeat.wav"
    EXPLOSION = "sounds/explosion.wav"
    MENU_NAVIGATION = "sounds/menu_navigation.wav"
    PLAYER_DAMAGE = "sounds/player_damage.wav"
    PROJECTILE_IMPACT = "sounds/projectile_impact.wav"
    TANK_ENGINE = "sounds/tank_engine.wav"
    TANK_MOVEMENT = "sounds/tank_movement.wav"
    TANK_SHOOTING = "sounds/tank_shooting.wav"
    VICTORY = "sounds/victory.wav"
    WALL_COLLISION = "sounds/wall_collision.wav"


class MusicId(Enum):
    """Long tracks, streamed from disk by pygame.mixer.music instead of preloaded."""

    BACKGROUND = "sounds/background_music.wav"


class FontId(Enum):
    """Font files; a pygame Font is created per (font, size) on demand."""

    PRESS_START_2P = "fonts/PressStart2P-Regular.ttf"


ImageAsset = Union[ImageId, SpriteId, AnimationSheetId]

IMAGE_CATALOGS: Tuple[Type[Enum], ...] = (ImageId, SpriteId, AnimationSheetId)
ALL_CATALOGS: Tuple[Type[Enum], ...] = (*IMAGE_CATALOGS, SoundId, MusicId, FontId)

# The window icon is loaded before the display exists and through its own
# .ico parser, so it is deliberately kept out of the cached image catalogs.
WINDOW_ICON = "images/tanks_arena.ico"
