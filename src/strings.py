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
SETTINGS_FEWER_ITEMS = "Setting '{location}' must contain at least {minimum} item(s), got {value}."
SETTINGS_MORE_ITEMS = "Setting '{location}' must contain at most {maximum} item(s), got {value}."
SETTINGS_UNKNOWN_NAME = "Setting '{location}' must be one of: {allowed}; got {value!r}."
SETTINGS_SECTION_INVALID = "Setting '{location}' is invalid: {reason}"
SETTINGS_DUPLICATE_PLAYER_IDS = "player ids must be unique, got {player_ids}"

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

# --- Game objects ------------------------------------------------------------
COMPONENT_ALREADY_ATTACHED = "{component} is already attached to a game object."
COMPONENT_NOT_ATTACHED = "{component} is not attached to a game object."
COMPONENT_DUPLICATE = "{game_object} already has a {component_type}."
COMPONENT_NOT_FOUND = "{game_object} has no {component_type}."
COMPONENT_ADDED_TO_DESTROYED = "Cannot add {component} to destroyed {game_object}."
SCALE_NOT_POSITIVE = "Scale components must be positive, got {scale}."
