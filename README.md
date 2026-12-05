# Tanks Arena

A 2D tank battle game written in Python with Pygame, built step by step as
workshop material for professional game-development and software-engineering
practices.

## Current status

Implemented so far:

- Game window with configurable resolution, frame-rate cap and a custom icon.
- Main game loop with clean application exit.
- Validated JSON configuration (`config/settings.json`).
- Centralized, cached asset loading through an asset catalog.
- Loading screen with a time-based `Loading...` animation, per-frame time-sliced
  asset preloading and a configurable minimum display duration.
- Scene management: Main Menu (ID 0, background only) and Battle (ID 1).
  `STARTUP_SCENE` in `src/main.py` chooses which one follows loading.
- GameObject / Component architecture: `TransformComponent`,
  `SpriteComponent`, `AudioComponent`.
- Two configurable player tanks (Player 1 blue, Player 2 red) standing at their
  spawn points in the Battle scene.
- Input system: keyboard and DualSense controllers, logical actions and
  normalized axes per player, configurable device assignment and bindings.
  Tanks log their player's input events; there is no movement yet.

## Technology stack

- Python 3.9+
- [Pygame](https://www.pygame.org/) 2.6
- pytest for tests

## Project structure

```
tanks-arena/
├── assets/                 # images, sprites, animations, sounds, fonts
├── config/
│   └── settings.json       # adjustable game parameters
├── src/
│   ├── main.py             # entry point and game loop
│   ├── paths.py            # project-relative filesystem locations
│   ├── strings.py          # UI text and message templates
│   ├── window.py           # window creation
│   ├── settings/           # settings schema + validating loader
│   ├── resources/          # asset catalog, cache, resource manager, preloader, icon loader
│   ├── scenes/             # Scene base class, SceneId, SceneManager, one file per scene
│   ├── game_objects/       # GameObject, GameObjectCollection, Tank, tank factory
│   ├── components/         # Component base, transform, sprite, audio, input diagnostics
│   ├── input_system/       # actions, axis math, devices, sources, PlayerInput, InputSystem
│   └── ui/                 # colors, image scaling, text rendering, dots animation
├── tests/                  # pytest suite
└── tools/game_audio_generator/   # standalone tool that synthesized the game's sounds
```

## Environment preparation and installation

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt   # or requirements.txt for runtime only
```

## Running the game

```bash
python src/main.py
```

## Running the tests

```bash
python -m pytest
```

`pyproject.toml` puts `src/` on the import path, so tests import game modules
exactly as `main.py` does.

## Configuration reference

`config/settings.json` is validated at startup, before the window opens.
Missing keys fall back to defaults. Unknown keys, wrong types and
out-of-range values stop the game with a message naming the setting.

| Setting          | Type | Default | Valid range |
|------------------|------|---------|-------------|
| `display.width`  | int  | 1280    | ≥ 640       |
| `display.height` | int  | 720     | ≥ 360       |
| `display.fps`    | int  | 60      | 1 – 240     |
| `loading.min_loading_duration` | float | 1.0 | ≥ 0.0 (seconds) |
| `loading.dots_step_interval`   | float | 0.4 | ≥ 0.05 (seconds) |
| `battle.tank.scale`            | float | 0.35 | 0.05 – 4.0 |
| `battle.players`               | list  | 2 players | exactly 2 entries, unique `player_id` |
| `battle.players[i].player_id`  | int   | 1, 2 | ≥ 1 |
| `battle.players[i].tank_sprite` | sprite name | `BLUE_TANK`, `RED_TANK` | any `SpriteId` member name |
| `battle.players[i].spawn_position` | `{x, y}` | (160, 360), (1120, 360) | ≥ 0, world pixels, tank center |
| `battle.players[i].initial_direction_degrees` | float | 90, 270 | 0 – 360 |

Directions are in degrees, clockwise, with 0 = facing up (90 = right, 270 = left).

### Input (`input` section)

| Setting | Type | Default | Notes |
|---------|------|---------|-------|
| `input.controller_response.dead_zone` | float | 0.15 | 0 – 0.9; stick deflection below it reads as 0 |
| `input.controller_response.sensitivity` | float | 1.0 | 0.1 – 5.0; multiplier after the dead zone |
| `input.players[i].player_id` | int | 1, 2 | must match a `battle.players` id |
| `input.players[i].device` | `KEYBOARD` / `CONTROLLER` | `KEYBOARD` | which bindings are used |
| `input.players[i].controller_slot` | int | 0, 1 | 0 = first connected controller, 1 = second… |
| `input.players[i].keyboard` | list | see below | `{action, positive: [keys], negative: [keys]}` |
| `input.players[i].controller` | list | see below | `{action, axes, positive_buttons, negative_buttons}` |

Default bindings:

| Action | Player 1 keyboard | Player 2 keyboard | Controller (both) |
|--------|-------------------|-------------------|-------------------|
| `MOVE` (axis, +1 forward) | `w` / `s` | `up` / `down` | left stick Y, D-pad up/down |
| `ROTATE` (axis, +1 clockwise) | `d` / `a` | `right` / `left` | left stick X, D-pad right/left |
| `SHOOT` (button) | `space` | `return` | Cross, R1 |

Key names are pygame key names (`"space"`, `"right ctrl"`, `"return"`).
Controller names come from `src/input_system/dualsense_layout.py`. Two
keyboard players may not share a key, and two controller players may not
share a slot; both are reported at startup.

To give Player 2 a DualSense, set `"device": "CONTROLLER"` for player 2. For
two controllers, set both players to `CONTROLLER` with slots 0 and 1.

`min_loading_duration` keeps the loading screen visible at least that long
after start; it never delays the loading work itself.

The schema lives in `src/settings/game_settings.py`. Adding a setting means
adding one dataclass field there; the loader validates it automatically.

## Asset and resource management

- **Asset catalog** (`src/resources/asset_catalog.py`): one enum per asset
  directory. Code refers to `SpriteId.RED_TANK`, never to a raw file path.
- **ResourceManager**: the single owner of loaded assets. It loads each asset
  on first request, serves the cached instance afterwards and releases
  everything on shutdown. Images are converted to the display format once at
  load time (`convert_alpha`) so blitting stays fast.
- **AssetPreloader**: splits loading into small tasks. Each frame the loading
  scene runs tasks for up to half a frame's time (`load_for`), so loading runs
  at full speed while the animation keeps drawing. Images and sound effects
  are decoded up front. The music file is only checked for existence because
  it is streamed during playback. Fonts are created per size on demand.
- **Window icon**: `tanks_arena.ico` stores PNG images, which SDL cannot read
  directly, so `icon_loader.py` parses the ICO container and loads its largest
  (256×256) image.
- A missing or corrupt asset raises `AssetLoadError` with the file path. The
  test suite also checks that every cataloged file exists.

## Scene management

- `Scene` (`src/scenes/scene.py`) is the common interface: `on_enter`,
  `on_exit`, `handle_event`, `update(delta_time)`, `render(surface)`.
- A scene requests a transition by **returning a `SceneId` from `update`**.
  It never constructs another scene, so scenes stay decoupled.
- `SceneManager` owns the active scene and performs every switch: exit the
  old scene, build a fresh one from its registered factory, enter it.
- Scene factories are registered in `main.py`. `STARTUP_SCENE` there decides
  where the loading screen leads; change it to `SceneId.MAIN_MENU` when the
  menu is ready.

| Scene ID | Scene      | File                          |
|----------|------------|-------------------------------|
| 0        | Main Menu  | `src/scenes/main_menu_scene.py` |
| 1        | Battle     | `src/scenes/battle_scene.py`    |
| –        | Loading (initial scene, not a transition target) | `src/scenes/loading_scene.py` |

## Game objects and components

- **`GameObject`** (`src/game_objects/game_object.py`) is a container and
  lifecycle owner. It stores at most one component per type
  (`add_component`, `get_component`, `has_component`). It runs their hooks in
  insertion order and has an explicit state: `ACTIVE`, `INACTIVE` or
  `DESTROYED`.
- **Every GameObject gets a `TransformComponent`** automatically. It holds
  position (the object's center, `Vector2`), rotation (degrees, clockwise,
  0 = up) and per-axis scale. Every other component reads or changes it, so
  no component keeps its own copy of position or rotation.
- **Component lifecycle**: `on_attach` → `update` / `render` every frame
  while active → `on_destroy`. Every hook is optional.
- **`SpriteComponent`** draws the shared, cached image scaled and rotated by
  the transform, centered on the position, so the sprite turns around its
  center. The transformed copy is cached until the transform changes.
- **`AudioComponent`** plays catalog sounds through the cached ResourceManager
  and stays silent when no audio device exists.
- **`Tank`** derives from `GameObject` and only declares its composition and
  owner (`player_id`). `create_tank` builds a tank from `PlayerSettings`, so
  the Tank class contains no player-specific code.
- **`GameObjectCollection`** updates and renders a scene's objects and removes
  destroyed ones after the update pass. That is how an object will later
  leave the battle without other systems knowing about it.

## Input system

```
pygame events ─┐
               ▼
KeyboardDevice / ControllerRegistry(DualSenseController…)   ← physical devices (only place that knows keys/buttons)
               ▼
KeyboardSource / ControllerSource                           ← one player's bindings → action values
               ▼
PlayerInput (one per player)                                ← state + private event channel
               ▼
consumers: get_axis(MOVE), is_pressed(SHOOT), subscribe(listener)
```

- **Actions** (`InputAction`) are device-independent intentions: `MOVE` and
  `ROTATE` are AXIS actions in [-1, 1], `SHOOT` is a BUTTON action.
  "Move forward / backward" are the two directions of the `MOVE` axis (a 1D
  axis composite), so the `W` key and a pushed-up stick both mean `MOVE = +1`.
- **Axis rules** (`axis_math.py`, pure functions): opposing keys cancel to 0.
  Sticks get a rescaled per-axis dead zone, then sensitivity, then a clamp.
  When several sources feed one axis, the strongest wins.
- **DualSense**: raw pygame indices live only in `dualsense_layout.py`. The
  device flips vertical axes so up is +1 and maps triggers to [0, 1].
  Controllers occupy *slots* in connection order. Unplugging frees the slot
  (that player's input returns to neutral), and a reconnected controller
  fills the free slot again.
- **Polling, then events**: each frame the InputSystem polls device *state*
  and `PlayerInput.apply` derives events by comparing with the previous
  frame. That cannot miss a release, and two players on one keyboard simply
  read different keys of the same snapshot.
- **Events**: `PRESSED` / `RELEASED` for buttons. `AXIS_CHANGED` when an axis
  moves by at least 0.01, and always when it reaches -1, 0 or +1.
  Consumers poll `get_axis` for continuous behavior and subscribe for
  one-shot reactions.
- **Routing**: every player has their own `PlayerInput` and listeners. A
  consumer subscribes only to its own player's input, so it cannot see or
  consume another player's events.
- **Game loop**: it passes events to `InputSystem.handle_event` (device
  connections only) and calls `InputSystem.update()` before the scene
  updates. It never inspects a key.
- **Diagnostics**: `InputDiagnosticsComponent` is attached to each tank in
  the Battle scene and logs that player's events (run the game and watch the
  terminal). It subscribes on attach and unsubscribes on destroy, the
  pattern future movement and weapon components will follow.

## Architectural decisions

- **Settings load before the window, assets load inside the loop.** The
  resolution comes from settings, and parsing them takes milliseconds.
  Image conversion needs an open display, and loading inside the loop
  keeps the window responsive.
- **Time budget instead of one asset per frame.** With a 60 FPS cap, one asset
  per frame would limit loading to 60 assets per second. A budget loads as
  much as fits in half a frame.
- **The loading progress percentage is tracked but not shown.** Loading
  currently finishes in about 0.1 s, far inside the 1 s minimum, so a progress
  bar would only jump straight to 100%. `AssetPreloader.progress` is available
  if loading grows.
- **Dataclass schema as configuration contract.** Defaults, types and bounds
  are declared in one place instead of hand-written `if` checks.
- **Generic `AssetCache`.** Caching policy is separated from pygame loading
  details, so it is reusable for every asset type and testable without files.
- **Composition over inheritance for entities.** Capabilities are components
  rather than subclasses, so future movement, weapon and health systems plug
  into any GameObject instead of growing a Tank class.
- **Input state is polled, events are derived.** More predictable than
  replaying KEYDOWN/KEYUP events, and the same code serves keyboard and sticks.
- **One component per type, looked up by exact class.** Simple, predictable
  and O(1). Entities that need two of something will get a component that
  holds a list.
