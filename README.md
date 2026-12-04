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
- Scene management: Main Menu (ID 0, background only) and Battle (ID 1, black
  screen) placeholders. After loading, the game currently starts in **Battle**.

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
