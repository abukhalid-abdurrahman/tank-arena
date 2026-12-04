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
- Incremental asset preloading, one asset per frame, ready to drive a loading screen.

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
│   └── resources/          # asset catalog, cache, resource manager, preloader, icon loader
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

The schema lives in `src/settings/game_settings.py`. Adding a setting means
adding one dataclass field there; the loader validates it automatically.

## Asset and resource management

- **Asset catalog** (`src/resources/asset_catalog.py`): one enum per asset
  directory. Code refers to `SpriteId.RED_TANK`, never to a raw file path.
- **ResourceManager**: the single owner of loaded assets. It loads each asset
  on first request, serves the cached instance afterwards and releases
  everything on shutdown. Images are converted to the display format once at
  load time (`convert_alpha`) so blitting stays fast.
- **AssetPreloader**: splits loading into small tasks that the game loop runs
  one per frame, so the window keeps responding and progress can be shown.
  Images and sound effects are preloaded. Fonts (created per size) and music
  (streamed from disk) are resolved on demand.
- **Window icon**: `tanks_arena.ico` stores PNG images, which SDL cannot read
  directly, so `icon_loader.py` parses the ICO container and loads its largest
  (256×256) image.
- A missing or corrupt asset raises `AssetLoadError` with the file path. The
  test suite also checks that every cataloged file exists.

## Architectural decisions

- **Settings load before the window, assets load inside the loop.** The
  resolution comes from settings, and parsing them takes milliseconds.
  Image conversion needs an open display, and loading inside the loop
  keeps the window responsive.
- **Dataclass schema as configuration contract.** Defaults, types and bounds
  are declared in one place instead of hand-written `if` checks.
- **Generic `AssetCache`.** Caching policy is separated from pygame loading
  details, so it is reusable for every asset type and testable without files.
