"""User-facing text and message templates.

Keeping text in one module keeps raw strings out of game logic and gives
a single place to edit wording later (or to add localization).
"""

WINDOW_TITLE = "Tanks Arena"

# --- Settings errors -------------------------------------------------------
SETTINGS_FILE_NOT_FOUND = "Settings file not found: {path}"
SETTINGS_INVALID_JSON = "Settings file {path} is not valid JSON (line {line}, column {column}): {reason}"
SETTINGS_NOT_AN_OBJECT = "Setting '{location}' must be a JSON object."
SETTINGS_UNKNOWN_KEYS = "Unknown setting(s) in '{location}': {keys}"
SETTINGS_WRONG_TYPE = "Setting '{location}' must be of type {expected}, got {actual}."
SETTINGS_BELOW_MINIMUM = "Setting '{location}' must be >= {minimum}, got {value}."
SETTINGS_ABOVE_MAXIMUM = "Setting '{location}' must be <= {maximum}, got {value}."
SETTINGS_ROOT_LOCATION = "<root>"

# --- Asset errors ----------------------------------------------------------
ASSET_FILE_NOT_FOUND = "Asset file not found: {path}"
ASSET_DECODE_FAILED = "Could not load asset {path}: {reason}"
ICO_INVALID = "Invalid .ico file: {reason}"

# --- Log messages ----------------------------------------------------------
LOG_SOUNDS_DISABLED = "Audio device unavailable; sounds will not be preloaded."
LOG_PRELOAD_COMPLETE = "Preloaded {count} assets in {seconds:.2f}s"
LOG_STARTUP_FAILED = "Tanks Arena failed to start: {error}"

# --- Scenes ----------------------------------------------------------------
LOADING_TEXT = "Loading"
SCENE_NOT_REGISTERED = "No scene registered for id {scene_id!r}"
