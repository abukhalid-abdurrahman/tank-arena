"""Filesystem locations used by the game.

Every path is derived from the project root, so the game starts correctly no
matter which working directory it is launched from.
"""

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = PROJECT_ROOT / "assets"
CONFIG_DIR = PROJECT_ROOT / "config"
SETTINGS_FILE = CONFIG_DIR / "settings.json"
LEVELS_DIR = CONFIG_DIR / "levels"
