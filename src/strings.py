"""User-facing text and message templates.

Keeping text in one module keeps raw strings out of game logic and gives
a single place to edit wording later (or to add localization).
"""

WINDOW_TITLE = "Tanks Arena"

# --- Settings errors -------------------------------------------------------
SETTINGS_FILE_NOT_FOUND = "Settings file not found: {path}"
SETTINGS_INVALID_JSON = "Settings file {path} is not valid JSON (line {line}, column {column}): {reason}"
SETTINGS_NOT_AN_OBJECT = "Setting '{location}' must be a JSON object."
SETTINGS_MISSING_KEYS = "Missing required setting(s) in '{location}': {keys}"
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
INPUT_BUTTON_HAS_NEGATIVE = "button action {action} cannot have negative keys"
INPUT_BUTTON_HAS_AXES = "button action {action} can only use positive buttons"
INPUT_BINDING_EMPTY = "binding for {action} has no axes or buttons"
INPUT_DUPLICATE_ACTIONS = "each action may be bound only once per device, duplicated: {actions}"
INPUT_SHARED_CONTROLLER_SLOT = "controller players must use different controller slots, got {slots}"
INPUT_PLAYERS_MISSING = "no input configuration for battle player(s) {player_ids}"

# --- Asset errors ----------------------------------------------------------
ASSET_FILE_NOT_FOUND = "Asset file not found: {path}"
ASSET_DECODE_FAILED = "Could not load asset {path}: {reason}"
ASSET_NOT_A_FONT = "not a TrueType or OpenType font file"
ICO_INVALID = "Invalid .ico file: {reason}"

# --- Log messages ----------------------------------------------------------
LOG_SOUNDS_DISABLED = "Audio device unavailable; sounds will not be preloaded."
LOG_PRELOAD_COMPLETE = "Preloaded {count} assets in {seconds:.2f}s"
LOG_STARTUP_FAILED = "Tanks Arena failed to start: {error}"

# --- Scenes ----------------------------------------------------------------
LOADING_TEXT = "Loading"
SCENE_NOT_REGISTERED = "No scene registered for id {scene_id!r}"
SCENE_NOT_ENTERED = "The scene's {part} exists only after the scene has been entered."

# --- Game objects ------------------------------------------------------------
COMPONENT_ALREADY_ATTACHED = "{component} is already attached to a game object."
COMPONENT_NOT_ATTACHED = "{component} is not attached to a game object."
COMPONENT_DUPLICATE = "{game_object} already has a {component_type}."
COMPONENT_NOT_FOUND = "{game_object} has no {component_type}."
COMPONENT_ADDED_TO_DESTROYED = "Cannot add {component} to destroyed {game_object}."
SCALE_NOT_POSITIVE = "Scale components must be positive, got {scale}."

# --- Input -----------------------------------------------------------------
LOG_CONTROLLER_CONNECTED = "Controller connected: {name} (instance {instance_id}) -> slot {slot}"
LOG_CONTROLLER_DISCONNECTED = "Controller disconnected: instance {instance_id} (slot {slot} is free)"
INPUT_UNKNOWN_KEY = "Player {player_id}: unknown key name {key_name!r} bound to {action}"
INPUT_KEY_SHARED = "Key {key_name!r} is bound for both player {first} and player {second} on the shared keyboard"
INPUT_UNKNOWN_PLAYER = "No input configured for player {player_id}"
INPUT_WRONG_ACTION_TYPE = "{action} is a {actual} action, not a {expected} action"

# --- Physics -----------------------------------------------------------------
MASS_NOT_POSITIVE = "Mass must be positive, got {mass}."

# --- Combat ------------------------------------------------------------------
AMMUNITION_INITIAL_ABOVE_MAXIMUM = "initial ammunition ({initial}) exceeds the maximum ({maximum})"
AMMUNITION_INVALID = "Ammunition needs maximum >= 1 and 0 <= initial <= maximum, got initial {initial}, maximum {maximum}."
HEALTH_NOT_POSITIVE = "Maximum health must be positive, got {maximum}."
DAMAGE_NEGATIVE = "Damage cannot be negative, got {amount}."
DURATION_NEGATIVE = "Duration cannot be negative, got {duration}."
DURATION_NOT_POSITIVE = "Duration must be positive, got {duration}."
HEAL_NEGATIVE = "Healing cannot be negative, got {amount}."
REFILL_NEGATIVE = "Refill amount cannot be negative, got {amount}."
ANIMATION_WITHOUT_FRAMES = "An animation needs at least one frame."

# --- Audio -------------------------------------------------------------------
AUDIO_MUTE_KEY_TAKEN = "mute key {key_name!r} is also bound to player {player_id}"
SETTINGS_HUD_TOO_WIDE = (
    "the HUD needs {hud_width} px but display.width is {width} "
    "(2 x margin + 2 x player_panel_width + match_panel_width + 2 x padding); "
    "make the HUD panels narrower or the window wider"
)
AUDIO_UNKNOWN_MUTE_KEY = "Unknown mute key name {key_name!r}"

# --- Rounds ------------------------------------------------------------------
ROUND_PLAYER_WINS = "PLAYER {player_id} WINS"
ROUND_DRAW = "DRAW"
ROUND_NEXT_IN = "NEXT ROUND IN {seconds}"
MATCH_FINAL_SCORE = "FINAL SCORE {scores}"
MATCH_SCORE_SEPARATOR = " : "
BATTLE_PAUSED = "PAUSED"
BATTLE_FIGHT = "FIGHT!"
LOG_MATCH_FINISHED = "Match finished: {result} (scores {scores})"
LOG_MATCH_WINNER = "player {player_id} wins"
LOG_MATCH_DRAW = "draw"
STATE_NOT_REGISTERED = "{machine} has no state {state}."
ROUND_UNKNOWN_PLAYER = "Player {player_id} is not taking part in this round."
PHASE_TRANSITION_INVALID = "{machine} cannot go from {current} to {requested}."
COUNTDOWN_NEGATIVE = "A countdown cannot last a negative time, got {duration}."
SETTINGS_START_COUNTDOWN_TOO_SHORT = (
    "'battle.match.start_countdown' ({start_countdown}) must be at least "
    "'battle.rounds.countdown_duration' ({countdown})."
)

# --- Levels and arena --------------------------------------------------------
LEVEL_ROWS_UNEVEN = "every row of 'tiles' must have {columns} cells, row {row} has {actual}"
LEVEL_UNKNOWN_SYMBOL = "unknown tile symbol {symbol!r} at column {column}, row {row}; known symbols: {known}"
LEVEL_TOO_SHORT = "a level needs at least {minimum} rows, got {rows}"
LEVEL_TOO_NARROW = "a level needs at least {minimum} columns, got {columns}"
LEVEL_DUPLICATE_SPAWNS = "each player may have only one spawn point, got player ids {player_ids}"
LEVEL_SPAWN_OUTSIDE = "spawn point of player {player_id} at ({column}, {row}) lies outside the {columns}x{rows} grid"
LEVEL_SPAWN_ON_WALL = "spawn point of player {player_id} at ({column}, {row}) is inside a non-empty cell {symbol!r}"
LEVEL_SPAWN_MISSING = "level {path} has no spawn point for player(s) {player_ids}"
LEVEL_LARGER_THAN_WINDOW = (
    "level {path} is {level_width}x{level_height} px but the window is {window_width}x{window_height}; "
    "enlarge display.width/height or use a smaller level (columns x rows x tile_size)"
)
LEVEL_SPAWN_BLOCKED = "spawn point of player {player_id} in level {level!r} is blocked by {blockers}"
ARENA_EDGE = "the edge of the arena"
ARENA_ALREADY_POPULATED = "the arena's walls and obstacles were already created"

# --- Menus and HUD -------------------------------------------------------------
MENU_EMPTY = "A menu needs at least one item."
MENU_VALUE_ITEM = "{label}  {value}"
MENU_MARKER_LEFT = ">"
MENU_MARKER_RIGHT = "<"
MENU_TITLE = "TANKS ARENA"
MENU_SETTINGS_TITLE = "SETTINGS"
MENU_START_GAME = "START GAME"
MENU_SETTINGS = "SETTINGS"
MENU_EXIT = "EXIT"
MENU_MUSIC_VOLUME = "MUSIC"
MENU_EFFECTS_VOLUME = "EFFECTS"
MENU_SOUND = "SOUND"
MENU_SOUND_ON = "ON"
MENU_SOUND_OFF = "OFF"
MENU_BACK = "BACK"
MENU_PERCENT = "{percent}%"
MENU_HINT = "MOVE: SELECT    FIRE: CONFIRM"
MENU_SETTINGS_HINT = "MOVE: SELECT    TURN: CHANGE    PAUSE: BACK"
PAUSE_RESUME = "RESUME"
PAUSE_RESTART = "RESTART"
PAUSE_MAIN_MENU = "MAIN MENU"
PAUSE_EXIT = "EXIT"
PAUSE_OWNER = "MENU: PLAYER {player_id}"
MATCH_END_CONTINUE = "PRESS FIRE TO CONTINUE"
HUD_PLAYER = "P{player_id}"
HUD_HEALTH = "{current}/{maximum}"
HUD_DESTROYED = "DESTROYED"
HUD_AMMUNITION = "{count}"
HUD_AMMUNITION_EMPTY = "EMPTY"
HUD_EFFECT_SECONDS = "{seconds}"
HUD_ROUND = "ROUND {number}/{total}"
HUD_SCORE = "{first} : {second}"
