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
- Scene management: Main Menu (ID 0) and Battle (ID 1). The game opens on
  the main menu after loading (`STARTUP_SCENE` in `src/main.py`).
- Main menu: background art, logo, `START GAME`, `SETTINGS` (music volume,
  effects volume, sound on/off, live for the session) and `EXIT`. Both
  players navigate it with keyboard or DualSense.
- GameObject / Component architecture: `TransformComponent`,
  `SpriteComponent`, `AudioComponent`.
- Two configurable player tanks (Player 1 blue, Player 2 red), placed at the
  spawn points of the level being played.
- Arena from a level file (`config/levels/twin_forts.json`): a tiled grass
  floor, stone walls autotiled from a tileset (corners, ends, straight runs),
  and obstacles: crates and oil barrels (destroyed by shells) and rock piles
  (indestructible, with a pixel-precise collider). Objects are depth-sorted,
  so a tank behind a wall is partly hidden by it.
- Input system: keyboard and DualSense controllers, logical actions and
  normalized axes per player, configurable device assignment and bindings.
- Physics: a generic `PhysicsSystem` with oriented-box colliders (SAT) and
  pixel-mask colliders, collision layers, static and dynamic bodies, sliding
  collision response and world bounds, run on a fixed timestep.
- Tank movement with inertia: acceleration, braking, coasting and rotational
  inertia, all configurable.
- Movement effects: track marks on the ground, pooled dust particles and an
  engine sound that follows how hard the tank works.
- Combat: both tanks shoot with the Shoot action. Shells fly through the
  physics system, damage the enemy tank's health and never the shooter.
  Finite ammunition, fire-rate cooldown, muzzle flash, impact sparks,
  explosion, smoke, and firing and impact sounds. A health bar above each
  tank shows its remaining health. A tank with no health left explodes and
  leaves the battle.
- Match of five rounds, fully automatic: per round a countdown shown on
  screen (5 s before the first round, 3 s before the others; tanks locked at
  their spawn points), the fight, and the result.
  The last tank standing wins the round and a point (both destroyed in the
  same frame is a draw, no points). Controls lock, the explosion plays out,
  the result (`PLAYER 1 WINS`, `PLAYER 2 WINS` or `DRAW`) is shown with a
  countdown and a victory or draw jingle, and the next round resets tanks,
  shells, bonuses, crates and track marks while the walls stay. After the
  fifth round the match is over (most points wins, equal points is a draw):
  the final result and score stay on screen and are logged; after a short
  delay Fire continues to the main menu.
- HUD: a strip along the top with each player's health bar (current/max,
  low-health colour, `DESTROYED`), ammunition (`EMPTY` when out), active
  bonuses with their remaining seconds, `ROUND x/5` and both scores. Each
  flow state declares which parts it shows. `FIGHT!` flashes when a round
  starts.
- Pause menu: `Escape` (Player 1), `P` (Player 2) or OPTIONS on a controller
  freezes the countdown, the fight or the round result and opens a menu
  owned by the player who paused: `RESUME` (same key also resumes exactly
  where it stopped), `RESTART` (a new match from round 1 with the long
  countdown), `MAIN MENU` and `EXIT`. The match end cannot be paused.
- Bonuses: health, speed, shield and weapon (ammunition) pickups appear at
  random free spots during a round, are collected by driving over them and
  expire if nobody takes them. Speed and shield are timed effects; a shield
  shows a bubble around the tank that blinks before it ends.
- Audio: central `AudioMixer` with separate effects and music volumes, mute
  (the `M` key by default), background music declared per scene, and
  independent engine loops per tank.

## Technology stack

- Python 3.9+
- [Pygame](https://www.pygame.org/) 2.6
- pytest for tests

## Project structure

```
tanks-arena/
├── assets/                 # images, sprites, animations, sounds, fonts
├── config/
│   ├── settings.json       # adjustable game parameters
│   └── levels/             # arena layouts (ASCII grid, spawn points, ground)
├── src/
│   ├── main.py             # entry point and game loop
│   ├── application.py      # ApplicationLifetime: the single "please quit" path
│   ├── paths.py            # project-relative filesystem locations
│   ├── strings.py          # UI text and message templates
│   ├── window.py           # window creation
│   ├── settings/           # settings schema + validating loader
│   ├── resources/          # asset catalog, cache, resource manager, preloader, icon loader
│   ├── scenes/             # Scene base class, SceneId, SceneManager, one file per scene, battle flow states
│   ├── math_utils.py       # move_towards, sign
│   ├── game_objects/       # GameObject, GameObjectCollection, draw order, Tank, Projectile and their factories
│   ├── components/         # transform, sprite, audio, physics, movement, combat and effect components
│   ├── physics/            # shapes (box, pixel mask), SAT + mask detection, narrow phase, response, layers, bounds, PhysicsSystem
│   ├── audio/              # AudioMixer (sound effects, loops, music, volumes, mute), mute hotkey
│   ├── combat/             # cooldown, muzzle pose, launch contract, impact event, damage eligibility
│   ├── state_machines/     # generic Countdown, PhaseMachine and GameStateMachine (no game knowledge)
│   ├── rounds/             # RoundReferee, RoundLifecycle, Scoreboard, MatchManager
│   ├── battle/             # Battlefield (the live world of a match, reset between rounds), PlayerStatus read model
│   ├── arena/              # LevelDefinition, wall autotiling and merging, obstacles, ground, Arena
│   ├── bonuses/            # BonusType, Bonus entity, BonusEffects (rules), BonusFactory, BonusSpawner
│   ├── status/             # Stat, StatusEffect: timed stat multipliers (speed boost, shield)
│   ├── effects/            # animation clips/player, effect factory, combat effects, particles, ground decals
│   ├── input_system/       # actions, axis math, devices, sources, PlayerInput, InputSystem
│   └── ui/                 # HUD, menus (pure Menu logic, MenuView, main menu, pause menu), menu input translation,
│                           # text cache, colors, image scaling, dots animation, round result banner, center text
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
| `display.height` | int  | 720     | ≥ 480 (the menus are laid out in fixed pixels) |
| `display.fps`    | int  | 60      | 1 – 240     |
| `loading.min_loading_duration` | float | 1.0 | ≥ 0.0 (seconds) |
| `loading.dots_step_interval`   | float | 0.4 | ≥ 0.05 (seconds) |
| `battle.tank.scale`            | float | 0.35 | 0.05 – 4.0 |
| `battle.tank.mass`             | float | 1.0 | > 0 (relative; equal masses push each other equally) |
| `battle.players`               | list  | 2 players | exactly 2 entries, unique `player_id` |
| `battle.players[i].player_id`  | int   | 1, 2 | ≥ 1 |
| `battle.players[i].tank_sprite` | sprite name | `BLUE_TANK`, `RED_TANK` | any `SpriteId` member name |

Two size rules span several settings and are checked at startup too:
the HUD strip (`ui.hud.strip_width`: 2 × margin + 2 × player panel + match
panel + 2 × padding, 1020 px by default) must fit `display.width`, and the
level (columns × rows × tile size, 1280 × 720 for the shipped level) must fit
the window. The world is drawn 1:1 with no camera or scaling, so a larger
level would be cut off; a smaller one gets a black border.

Where each tank starts is not a player setting: spawn points belong to the
level (see *Level files* below). Directions are in degrees, clockwise, with
0 = facing up (90 = right, 270 = left).

### Physics (`battle.physics` section)

| Setting | Default | Meaning |
|---------|---------|---------|
| `update_rate_hz` | 120 | fixed physics steps per second (30 – 480) |
| `max_substeps` | 8 | most physics steps per rendered frame; time beyond is dropped |
| `solver_iterations` | 4 | collision resolution passes per step |
| `restitution` | 0.0 | bounce: 0 = slide/stop, 1 = fully elastic |

### Tank (`battle.tank` section)

Speeds are in px/s, accelerations in px/s², angles in degrees/s and deg/s².

| Setting | Default | Meaning |
|---------|---------|---------|
| `collider.width` / `.height` | 56 / 66 | hull size in world pixels (independent of the sprite) |
| `collider.offset` | `{x: 0, y: 2}` | hull center relative to the tank center, in tank-local axes |
| `collider.layer` / `.mask` | `TANK` / `[TANK, OBSTACLE, BOUNDARY, PROJECTILE, BONUS]` | what the tank is, what it collides with (`CollisionLayer` names) |
| `max_health` | 100 | hit points; every round starts at full health |
| `health_bar.width` / `height` / `border` | 56 / 7 / 1 | bar size in screen pixels (not scaled with the tank) |
| `health_bar.offset` | 48 | px from the tank center straight up the screen to the bar center |
| `health_bar.low_health_fraction` | 0.3 | at or below this share of health the bar turns red |
| `shield_indicator_radius` | 46 | radius in px of the bubble drawn while a shield bonus is active |
| `movement.forward_acceleration` / `reverse_acceleration` | 240 / 170 | how quickly speed builds up |
| `movement.max_forward_speed` / `max_reverse_speed` | 190 / 110 | top speeds |
| `movement.brake_deceleration` | 520 | slowing down when input opposes motion |
| `movement.coast_deceleration` | 300 | rolling to a stop with no input |
| `movement.angular_acceleration` | 320 | how quickly turning builds up |
| `movement.max_angular_velocity` | 110 | top turning rate |
| `movement.angular_deceleration` | 480 | turning slows down on release or reversal |
| `track_marks.spacing` / `width` / `opacity` | 10 / 52 / 0.35 | imprint every N px travelled; imprint width; alpha 0–1 |
| `dust.max_particles` | 96 | pool size per tank (oldest recycled when full) |
| `dust.emission_rate` / `min_speed` | 36 / 20 | puffs per second at full speed; no dust below this speed |
| `dust.lifetime` / `size` / `opacity` / `drift_speed` | 0.9 / 30 / 0.55 / 14 | puff lifetime (s), largest frame size (px), alpha, random drift (px/s) |
| `dust.track_offset` | `{x: 20, y: 30}` | rear of each track relative to the center (x mirrored for the other track) |
| `engine_sound.engine_sound` / `tracks_sound` | `TANK_ENGINE` / `TANK_MOVEMENT` | `SoundId` names of the two loops |
| `engine_sound.idle_volume` / `max_volume` / `tracks_max_volume` | 0.12 / 0.45 / 0.35 | loudness at rest and at full effort |
| `engine_sound.volume_change_rate` | 1.5 | volume change per second (smooth swell and fade) |

### Weapon (`battle.tank.weapon` section)

| Setting | Default | Meaning |
|---------|---------|---------|
| `cooldown` | 0.45 | seconds between shots; holding Shoot fires at this rate |
| `muzzle_offset` | `{x: 0, y: -38}` | barrel tip relative to the tank center, in tank-local axes (negative y = forward) |
| `fire_sound` | `TANK_SHOOTING` | `SoundId` played per successful shot |
| `ammunition.maximum` / `initial` | 30 / 30 | finite supply; `initial` must not exceed `maximum` |
| `projectile.speed` | 560 | px/s |
| `projectile.damage` | 20 | health removed per hit |
| `projectile.lifetime` | 2.5 | seconds before an unspent shell disappears (range = speed × lifetime) |
| `projectile.sprite` / `length` | `SHELL` / 16 | `SpriteId` of the shell and its on-screen length in px |
| `projectile.collider` | 5×12, `PROJECTILE` / `[TANK, OBSTACLE]` | shell hitbox and what it can hit |

### Combat effects (`battle.effects` section)

`muzzle_flash`, `bullet_impact`, `explosion`, `smoke`, `large_explosion` and
`large_smoke` each describe one animation:

| Setting | Meaning |
|---------|---------|
| `sheet` | `AnimationSheetId` name (required) |
| `frame_duration` | seconds per frame; the effect lasts frames × duration |
| `size` | size in px of the largest frame |
| `opacity` | 0–1 |
| `offset` | world-space shift from the spot that triggered it (smoke rises 6 px) |

`target_hit` (a hit that dealt damage, sound `PLAYER_DAMAGE`), `obstacle_hit`
(anything else, sound `PROJECTILE_IMPACT`), `tank_destroyed` (large smoke
and explosion, sound `EXPLOSION`), `obstacle_destroyed` (a crate or barrel
shot to pieces: smoke and explosion, sound `EXPLOSION`) and
`bonus_collected` (a spark, sound `BONUS_PICKUP`) are *effect bursts*. Each lists which
effects to spawn, drawn in order (`EffectId` names), and which `sound` to play.

### Match (`battle.match` section)

| Setting | Default | Meaning |
|---------|---------|---------|
| `total_rounds` | 5 | rounds per match (≥ 1); all of them are always played |
| `start_countdown` | 5.0 | the match-start countdown: seconds before the first round's fight (replaces `rounds.countdown_duration` for round 1); must be ≥ `rounds.countdown_duration` |
| `points_per_round_win` | 1 | points a round win is worth (≥ 1); a draw is worth nothing |

### Rounds (`battle.rounds` section)

| Setting | Default | Meaning |
|---------|---------|---------|
| `countdown_duration` | 3.0 | the round countdown: seconds tanks wait at their spawn points, controls locked, before the fight of rounds 2 and later |
| `ending_duration` | 1.5 | seconds from the deciding hit until the result appears (explosion plays out, survivor rolls to a stop) |
| `result_duration` | 3.0 | the round transition delay: seconds the result is shown before the next round is prepared |
| `victory_sound` / `draw_sound` | `VICTORY` / `DEFEAT` | `SoundId` played when the result appears |

### Bonuses (`battle.bonuses` section)

| Setting | Default | Meaning |
|---------|---------|---------|
| `enabled` | true | spawn bonuses at all |
| `initial_delay` | 4.0 | seconds into a round before the first bonus |
| `spawn_interval` | 7.0 | seconds between spawns while the arena is below `max_active` |
| `respawn_delay` | 5.0 | minimum seconds after a bonus is collected or expires before the next spawn |
| `max_active` | 2 | bonuses lying in the arena at the same time (1–16) |
| `spawn_attempts` | 30 | random spots tried per spawn; if none is free the spawn is skipped |
| `edge_margin` | 40 | px between a bonus collider and the arena edge |
| `clearance` | 40 | px of free space required around a new bonus (tanks, walls, shells, bonuses) |
| `lifetime` | 12.0 | seconds an uncollected bonus stays in the arena |
| `size` | 40 | on-screen size of the pickup sprite |
| `collider` | 32×32, `BONUS` / `[TANK]` | pickup trigger area (always a trigger: nothing is pushed) |
| `pool` | all four types | `BonusType` names to choose from uniformly; repeat a name to make it more likely |
| `health.sprite` / `amount` | `HEALTH_BONUS` / 40 | health restored (never above maximum) |
| `speed.sprite` / `multiplier` / `duration` | `SPEED_BOOST_BONUS` / 1.5 / 6.0 | top speed and acceleration factor, seconds |
| `shield.sprite` / `duration` | `DEFENSIVE_SHIELD_BONUS` / 5.0 | seconds without taking damage |
| `weapon.sprite` / `ammunition` | `WEAPON_UPGRADE_BONUS` / 15 | rounds added (never above maximum) |

### Arena (`battle.arena` section)

| Setting | Default | Meaning |
|---------|---------|---------|
| `level` | `twin_forts.json` | file name inside `config/levels/` |
| `wall_layer` / `wall_mask` | `OBSTACLE` / `[TANK, PROJECTILE]` | collision filtering of the merged wall colliders |
| `pixel_mask_alpha_threshold` | 127 | pixel-mask colliders keep sprite pixels with alpha above this (0 – 254) |
| `crate`, `oil_barrel`, `three_rocks` | see below | one obstacle kind each |

Each obstacle kind:

| Setting | Crate | Oil barrel | Three rocks | Meaning |
|---------|-------|------------|-------------|---------|
| `sprite` | `CRATE` | `OIL_BARREL` | `THREE_ROCKS` | `SpriteId` name (required) |
| `size` | 50 | 42 | 96 | longest side in px, after transparent padding is trimmed |
| `collider_kind` | `BOX` | `BOX` | `PIXEL_MASK` | rectangle, or the sprite's own opaque pixels |
| `collider` | 48×48 | 38×38 | (unused size) | box size, offset, `layer`, `mask`; a pixel mask uses only layer and mask |
| `destructible` / `max_health` | true / 40 | true / 20 | false | shells destroy it when health runs out (2 shells, 1 shell) |

### Level files (`config/levels/*.json`)

A level is validated with the same loader and rules as `settings.json`.

```json
{
  "name": "Twin Forts",
  "tile_size": 40,
  "ground": {"sprite": "GRASS", "texture_size": 256},
  "tiles": ["################################", "#..............................#", "..."],
  "spawns": [{"player_id": 1, "column": 3, "row": 9, "direction_degrees": 90}, "..."]
}
```

| Key | Default | Meaning |
|-----|---------|---------|
| `name` | required | shown in error messages |
| `tiles` | required | one string per row, all the same length, ≥ 4×4. `#` wall, `.` empty, `c` crate, `b` oil barrel, `r` rock pile (placed at the cell center) |
| `spawns` | required | one per player: `player_id`, `column` and `row` in *grid units* (3 = the line between cells 2 and 3, 3.5 = a cell center), `direction_degrees` |
| `tile_size` | 40 | px per cell (8 – 256); the world is columns × rows cells |
| `ground.sprite` / `ground.texture_size` | `GRASS` / 256 | seamless texture and the size of one repetition, in px |

Checked when the file is loaded: even rows, known symbols, spawn points
inside the grid and not on a wall or obstacle cell, one spawn per player,
and a spawn for every battle player. Checked when the arena is built (it
depends on the tank's size): a tank fits at each spawn point without
touching a wall, an obstacle, the other tank or the arena's edge.
Problems stop the game with a message naming the level and the cause.

### Audio (`audio` section)

| Setting | Default | Meaning |
|---------|---------|---------|
| `effects_volume` | 0.8 | 0–1, multiplies every sound effect (per-sound levels such as engine idle are relative to it) |
| `music_volume` | 0.35 | 0–1 |
| `muted` | false | start muted; the volumes are kept for unmuting |
| `mute_key` | `m` | pygame key name that toggles mute in any scene; must not be a player's key |
| `channels` | 16 | mixer channels (8–64); two tanks keep 4 engine/track loops running |
| `music_fade_duration` | 1.0 | seconds of fade-in and fade-out when the music changes |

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
| `PAUSE` (button) | `escape` | `p` | OPTIONS |

Key names are pygame key names (`"space"`, `"right ctrl"`, `"return"`).
Controller names come from `src/input_system/dualsense_layout.py`. Two
keyboard players may not share a key, and two controller players may not
share a slot; both are reported at startup.

To give Player 2 a DualSense, set `"device": "CONTROLLER"` for player 2. For
two controllers, set both players to `CONTROLLER` with slots 0 and 1.

In menus the same actions are read as menu commands, so menus work with any
binding and any device:

| Action | Menu command |
|--------|--------------|
| `MOVE` forward / backward (stick, D-pad, `w`/`s`, `up`/`down`) | select previous / next button |
| `ROTATE` right / left | change the selected value (settings page) |
| `SHOOT` | confirm the selected button |
| `PAUSE` | back (settings → main page, pause menu → resume) |

A held direction moves the selection once; it re-arms only after the stick
returns near the center.

### UI (`ui` section)

Presentation only: nothing here changes gameplay. Sizes are in pixels,
durations in seconds.

| Setting | Default | Meaning |
|---------|---------|---------|
| `ui.hud.margin` / `padding` | 4 / 6 | gap from the screen edge / inside a panel |
| `ui.hud.panel_height` | 36 | height of the top HUD strip |
| `ui.hud.player_panel_width` / `match_panel_width` | 400 / 200 | panel widths (must fit the screen width together) |
| `ui.hud.font_size` / `small_font_size` | 12 / 8 | HUD text sizes |
| `ui.hud.health_bar_width` / `health_bar_height` | 150 / 16 | health bar size |
| `ui.hud.low_health_fraction` | 0.3 | 0–1; at or below it the bar turns to the warning colour |
| `ui.hud.icon_size` | 24 | ammunition and bonus icons |
| `ui.hud.fight_message_duration` | 0.8 | how long `FIGHT!` stays after the countdown |
| `ui.menu.title_font_size` / `button_font_size` / `hint_font_size` | 32 / 16 / 10 | menu text sizes |
| `ui.menu.button_width` / `button_height` / `button_spacing` | 360 / 44 / 12 | button column geometry |
| `ui.menu.logo_size` | 140 | main menu logo size |
| `ui.menu.navigate_sound` / `confirm_sound` / `back_sound` | `MENU_NAVIGATION` / `BUTTON_SELECTION` / `MENU_NAVIGATION` | `SoundId` names |
| `ui.menu.volume_step` | 0.1 | volume change per left/right press on the settings page |
| `ui.menu.match_end_continue_delay` | 1.5 | Fire is ignored this long after the match ends, so the result is seen |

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
- **Arena images are prepared once per arena**, never per tile or per frame:
  the floor is baked into one world-sized surface, the eleven wall pieces
  are cut from the tileset (`arena/wall_tiles.py` declares each piece's
  source rectangle) and stretched to one cell, each row run of walls is
  pre-rendered into one image, and each obstacle kind is trimmed and scaled
  once (its pixel mask, too). Building the whole arena takes about 5 ms.
- A missing or corrupt asset raises `AssetLoadError` with the file path. The
  test suite also checks that every cataloged file exists.
- **Animation atlas** (`src/resources/animation_atlas.py`): the animation
  sheets are hand-drawn strips with uneven frames (two rows for the
  explosion, scattered sparks for the impact), so each sheet's frame
  rectangles, facing direction and anchor are declared as data.
  `ResourceManager.get_animation_frames` slices a sheet once and caches the
  frames. A test checks that every rectangle lies inside its real image.

## Scene management

- `Scene` (`src/scenes/scene.py`) is the common interface: `on_enter`,
  `on_exit`, `handle_event`, `update(delta_time)`, `render(surface)`.
- A scene requests a transition by **returning a `SceneId` from `update`**.
  It never constructs another scene, so scenes stay decoupled.
- `SceneManager` owns the active scene and performs every switch: exit the
  old scene, build a fresh one from its registered factory, enter it.
- Scene factories are registered in `main.py`. `STARTUP_SCENE` there decides
  where the loading screen leads (the main menu).
- **One way to quit.** `ApplicationLifetime` (`src/application.py`) owns the
  "keep running" flag. The window's close button and both `EXIT` buttons call
  its `request_quit`; scenes receive that callable, not the lifetime. After the
  loop, `main.py` runs `SceneManager.shutdown()` (the active scene's `on_exit`:
  input listeners, sound loops, battle objects), releases cached resources and
  quits pygame, so every exit path cleans up the same way.
- **Music is declared per scene** (`music = MusicId.BACKGROUND`; `None` means
  silence). The SceneManager applies it on every switch. Asking for the
  track that is already playing changes nothing, so menu → battle keeps the
  music going, and loading stays silent.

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
- **Component lifecycle**: `on_attach` → `fixed_update` (per physics step)
  / `update` / `render` / `render_overlay` (per frame) while active →
  `on_destroy`.
  `on_active_changed` fires when the object is paused or resumed, and
  `on_collision` when the PhysicsSystem reports a contact. Every hook is
  optional.
- **`SpriteComponent`** draws the shared, cached image scaled and rotated by
  the transform, centered on the position, so the sprite turns around its
  center. The transformed copy is cached until the transform changes.
- **`AudioComponent`** plays sounds for its owner through the shared
  `AudioMixer`. It owns the owner's looping sounds: they pause with the
  object and always stop when it is destroyed.
- **`RigidBodyComponent`** (velocity, angular velocity, mass) makes an object
  dynamic. **`ColliderComponent`** (shape, offset, layer, mask, `enabled`)
  makes it solid. A collider without a rigid body is static.
- **`TankMovementComponent`** turns `MOVE` / `ROTATE` into velocity with
  inertia. **`TrackMarksComponent`**, **`DustComponent`** and
  **`EngineSoundComponent`** react to the resulting motion.
- Combat components (see *Combat system*): `HealthComponent`,
  `TeamComponent`, `AmmunitionComponent`, `WeaponComponent`,
  `ProjectileComponent`, `LifetimeComponent`, `MuzzleFlashComponent`,
  `WeaponSoundComponent`, `AnimationComponent`.
- **`StaticImageComponent`** draws a fixed, pre-rendered image with its
  bottom-center at the owner's position (used for wall rows).
- **Render layers and depth sorting** (`game_objects/draw_order.py`): the
  frame is drawn bottom to top as arena floor, ground decals (track marks),
  `GROUND_DECORATIONS` (bonuses), `WORLD` (walls, obstacles, tanks, shells),
  `EFFECTS` (explosions, smoke), then the overlay pass (health bars) and the
  scene's UI. A subclass declares `default_render_layer`; one object can
  override it (`GameObject(render_layer=...)`, used for effects). Within a
  layer, objects are **Y-sorted** by where they stand on the ground: the
  bottom of the collider's box, or the position for objects without a
  collider. Static scenery and moving objects share the `WORLD` layer on
  purpose: a tank north of a wall is drawn first and the wall covers it,
  a tank south of the wall is drawn over it. Sorting never moves anything,
  and equal depths keep insertion order (no flicker). Health bars use
  `render_overlay`, so a wall in front of a tank never hides its health.
- **Runtime creation**: objects created during play (shells, effects,
  bonuses) are built by their factory and registered through the
  Battlefield's single `spawn` function: into the object collection (update, render,
  cleanup) and, if they have a collider, into physics. Both registrations
  ignore duplicates. Objects added during an update start updating on the
  next frame; destroyed objects leave physics at the next step and the
  collection after the update pass, so no loop ever changes the list it is
  iterating.
- **`Tank`** derives from `GameObject` and only declares its composition and
  owner (`player_id`). `TankFactory` builds tanks from `PlayerSettings` and
  prepares the shared effect images once, so the Tank class contains no
  player-specific code.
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
- **Consumers**: `TankMovementComponent` polls its own player's
  `PlayerInput` axes every physics step. It never sees keys or buttons.

## Physics

```
Battlefield.update(dt)          (called by BattleScene.update, before MatchManager.update)
 ├─ FixedTimestep.advance(dt) → N steps of 1/update_rate_hz (capped at max_substeps)
 │    for each step:
 │      game_objects.fixed_update(step)   ← TankMovementComponent sets velocity
 │      physics.step(step)                ← integrate, then resolve collisions + bounds
 └─ game_objects.update(dt)               ← effects, sound
```

- **Generic**: `PhysicsSystem` works only with transform, rigid body and
  collider components. It never imports tanks, input, scenes or rendering
  (an architecture test checks this).
- **Detection**: a collider is an oriented rectangle (`RectangleShape`) or a
  pixel mask (`MaskShape`). The *broad phase* compares axis-aligned boxes
  (for a mask: its bounding rectangle) and rejects far pairs. The *narrow
  phase* (`physics/narrow_phase.py`) then picks the exact test: two
  rectangles use the Separating Axis Theorem (exact normal and depth);
  anything involving a mask rasterizes the rectangle and compares pixels with
  `pygame.mask` (see *Pixel-mask colliders*). `step` and `overlapping` use
  the same dispatch.
- **Layers**: each collider has a `layer` and a `mask`. A pair collides only
  if each one's mask contains the other's layer.
- **Response**: overlapping bodies are pushed apart along the normal, split
  by inverse mass (a static body never moves). Then only the velocity *into*
  the surface is removed, so a tank hitting a wall at an angle slides along
  it. `restitution` 0 means no bounce.
- **World bounds**: the scene passes the *arena's* size (from the level, not
  the window) to `WorldBounds`. The rotated collider's bounding box must
  stay inside, so no part of the hull leaves the arena. Bodies stop or slide along the edge and never bounce.
- **Fixed timestep**: physics always advances in equal steps, so motion and
  collisions are identical at 30 or 240 FPS, and a long frame cannot make a
  tank tunnel through another.
- **Triggers and collision events**: a collider created with
  `is_trigger=True` is detected and reported but never pushed apart. After
  each step, every contact is sent to both objects as a `CollisionEvent`
  (other object, normal, depth, estimated contact point) through
  `Component.on_collision`. Physics reports *who touched whom*; components
  decide what it means. Objects destroyed by a collision leave the
  simulation in the same step. An overlap is reported once per step for as
  long as it lasts; enter/exit events were not added because nothing needs
  them yet (a bonus is gone on first use).
- **Overlap query**: `PhysicsSystem.overlapping(shape, center, layers)`
  answers "what is in this area?" with the same box pre-check and narrow
  phase as the simulation. Nothing moves and nobody is notified. The bonus
  spawner uses it to find free spots (so bonuses never appear on walls or
  obstacles), and the arena uses it to check spawn points.
- **Pixel-mask colliders** (`MaskShape`, `physics/mask_collision.py`): built
  once from the obstacle's image *as drawn* (already scaled), keeping pixels
  above `pixel_mask_alpha_threshold`. Rotated masks are cached per whole
  degree. Overlap comes from `Mask.overlap`. Masks have no edges for SAT, so
  the normal is estimated from how the overlapping area changes when the
  other shape is nudged by one pixel (a finite-difference gradient), and
  the depth by stepping along that normal until nothing overlaps. A tank
  driving into the rock pile stops at its outline, not at its bounding box,
  and slides around its rounded sides. Precision is one pixel.
- **Performance** (measured with the Twin Forts level, 43 colliders, 16
  bonuses): checking all pairs in every solver pass cost ~7 ms per step,
  almost all of it spent *looking* at pairs of walls. Now candidate pairs are
  built once per step (static-static pairs and non-interacting layers are
  dropped, static boxes are computed once), and a moving object's box is
  rebuilt only after a contact moves it. A whole battle update now takes
  ~2.5 ms per frame (two physics steps included), and rendering ~1.7 ms.
  A spatial grid is still not needed: only a handful of objects move.

## Combat system

```
PlayerInput.SHOOT held
   ▼
WeaponComponent (fixed step)  ── enabled? ammo? cooldown ready?
   │  muzzle_pose(transform, offset)        → position + direction
   │  ProjectileLauncher.launch(request)    → ProjectileFactory → Projectile → scene spawn (objects + physics)
   │  ammunition.consume(); cooldown.start()
   └─ Shot event → MuzzleFlashComponent, WeaponSoundComponent

PhysicsSystem.step → shell's trigger collider touches something → ProjectileComponent.on_collision
   │  owner?             → ignored (the shell passes through its shooter)
   │  can_damage(...)?   → target's HealthComponent.take_damage
   │  shell stops and is destroyed
   └─ ProjectileImpact event → CombatEffects → explosion / sparks / smoke + sound
```

- **Separate responsibilities**: firing rules (`WeaponComponent`), supply
  (`AmmunitionComponent`), timing (`Cooldown`), aim (`muzzle_pose`),
  creation (`ProjectileFactory`), flight (`RigidBodyComponent` moved by the
  PhysicsSystem), expiry (`LifetimeComponent`), hits (`ProjectileComponent`),
  damage (`HealthComponent`), feedback (effects and sound components).
- **No device or scene knowledge**: the weapon asks `PlayerInput` for the
  logical Shoot action and hands projectiles to an injected launcher.
  `try_fire()` is public, so a future AI turret can shoot without input.
- **Holding Shoot** fires at the cooldown rate. The weapon runs in fixed
  steps, so the fire rate is exact at any frame rate.
- **Ownership and friendly fire**: each projectile keeps its owner and the
  owner's team. Physical collision (layers and masks) and damage
  eligibility (`combat/targeting.py`) are separate decisions. A shell
  ignores its owner, damages an object with health on another team, and
  stops harmlessly on anything else (walls, teammates). For two players each
  player is their own team.
- **Walls**: any collider on the `OBSTACLE` layer stops shells (there are no
  walls in the arena yet; the tests use a static wall fixture).
- **Health** only counts hit points and publishes `HealthChanged` events.
  It neither knows about projectiles nor destroys its owner.
- **Destruction**: `DestructibleComponent` turns "health depleted" into
  "destroy the owner" and publishes `Destroyed` (last position, attacker),
  exactly once. The tank leaves physics and the scene, its engine stops and
  its health bar disappears with it. The Battlefield forwards `Destroyed`
  to `CombatEffects` (explosion) and, for a tank, to the match (elimination).
- **Health bar**: `HealthBarComponent` reads the sibling `HealthComponent`
  each time it draws. Its geometry is a pure function
  (`health_bar_layout`): centered above the tank, offset straight up the
  screen, so it never turns with the tank. Health has no drawing code.
- **Effects**: `CombatEffects` listens to `ProjectileImpact` and `Destroyed`
  and plays the configured effect burst. Effects are separate short-lived
  GameObjects, so an explosion keeps playing after the tank that caused it is
  gone. The muzzle flash is drawn by a component on the tank, so it stays on
  the barrel while the tank moves.

## Animation system

- **Frames**: `ResourceManager.get_animation_frames(sheet)` slices a sheet
  once, using the declared atlas, and caches the frames.
- **Data**: `AnimationClip` holds the frames (scaled once by `EffectFactory`),
  frame duration, art direction and anchor. `frame_index_at(elapsed)` is the
  single time-to-frame mapping in the game.
- **Playback**: `AnimationPlayer` is pure timing driven by delta time: it plays
  once, detects completion and restarts on `play()`. `draw_frame` is the only
  drawing code: it rotates a frame and puts its anchor on a position.
- **Users**:
  - `AnimationComponent`: one-shot effect objects that destroy themselves
    when the clip ends (impact, explosion, smoke).
  - `MuzzleFlashComponent`: a clip drawn at the tank's current muzzle.
  - `DustComponent`: each particle plays the smoke clip stretched over its
    lifetime.
- Not implemented because nothing needs them yet: looping clips and
  switching between clips (no asset or gameplay feature uses them).

## Audio system

```
ResourceManager      loads + caches sounds, resolves music paths
      ▲
AudioMixer           channels, effects/music volume, mute, loops, music track   (the only pygame.mixer user at runtime)
      ▲
AudioComponent       per-object sounds; owns its loops (pause on deactivate, stop on destroy)
      ▲
gameplay listeners   EngineSoundComponent (motion), WeaponSoundComponent (Shot),
                     CombatEffects (ProjectileImpact, Destroyed), SceneManager (scene music)
```

- Gameplay code asks for sounds by `SoundId`. It never sees channels, files
  or pygame.
- **Channels**: a one-shot sound takes a free channel or is skipped. It never
  cuts off a running engine. `channels` is sized for the worst case.
- **Volumes**: every effect is played at `relative volume × effects_volume`.
  Changing a volume or muting updates running loops and the music
  immediately. Mute is a flag, so unmuting restores the previous levels.
- **Pause policy**: `pause_effects()` freezes every sound-effect channel
  (engines, shots, explosions, jingles) and `resume_effects()` continues
  them from where they stopped. Music keeps playing: a pause is a break,
  not silence. A loop its owner had paused (a parked tank's engine) stays
  paused after resuming.
- **Without an audio device** the mixer is disabled and every call is a
  no-op; the game runs silently.
- Not implemented because the features do not exist yet: bonus pickup and
  victory/defeat sounds, and an in-game volume menu (volumes come from
  `config/settings.json`).

## Tank movement and effects

- **Inertia**: each step the forward speed moves toward a target at a
  limited rate (`move_towards`). Input along the motion accelerates, input
  against it brakes to a full stop first, no input coasts to a stop.
  Rotation uses the same rules with its own rates. Moving and turning work
  at the same time, and a tank can turn on the spot.
- **Physics is the source of truth**: the current speed is read back from the
  rigid body each step, so a tank stopped by a wall does not keep a phantom
  speed.
- **Track marks** are stamped every `spacing` pixels actually travelled into
  one shared ground surface (`GroundDecals`), drawn under the tanks.
  Turning on the spot leaves no marks.
- **Dust** uses a per-tank `ParticlePool` (Object Pool pattern), so no
  objects are allocated while driving. Emission scales with speed, and each
  puff plays the smoke clip over its lifetime (see *Animation system*).
- **Engine sound**: two loops (engine and tracks) whose volume follows the
  smoothed "effort" (speed or turning rate). Pygame can't change pitch at
  runtime, so effort is expressed through volume.

## Game state management

State is split into domains. Each has one owner, and a higher level never
reaches into a lower one's details.

| Domain | Owner | States | Changes on |
|--------|-------|--------|------------|
| Application | `SceneManager` (+ `ApplicationLifetime`) | Loading → Main Menu ⇄ Battle | a scene returning a `SceneId`; `request_quit` |
| Game flow | `GameStateMachine` in `BattleScene` | Countdown, Battle, Round End, Match End, Paused | the match's phases, the Pause action |
| Match | `MatchManager` | INITIALIZING, PREPARING, IN_PROGRESS, FINISHED | time, the last round finishing |
| Round | `RoundLifecycle` | PREPARING, COUNTDOWN, PLAYING, ENDING, FINISHED | time, the referee's verdict |
| Object | components (`HealthComponent`, `TankControls`, …) | alive/destroyed, health, locked controls, status effects | gameplay events |

Reusable machinery lives in `src/state_machines/` and knows nothing about
tanks or rounds (an architecture test checks it):

- `Countdown`: delta-time driven; `update(dt)` returns `True` exactly once,
  on the frame it reaches zero; `cancel()` stops it for good. Pausing simply
  stops calling `update`.
- `PhaseMachine`: an enum, a transition table and an optional `Countdown`
  per phase. Used by the match and the round, whose phases only wait.
- `GameStateMachine`: one active `GameState` object with `enter(previous)`,
  `exit`, `handle_command`, `update` and `render`. Used for the game flow,
  whose states each behave differently.

### Game flow states (`src/scenes/battle_states.py`)

```
            ┌──────────── Pause ────────────┐ (resume returns to the state it froze)
            ▼                               │
COUNTDOWN ──(countdown over)──▶ BATTLE ──(round decided)──▶ ROUND_END ──(last round)──▶ MATCH_END
    ▲                                                          │
    └──────────────────────(next round prepared)───────────────┘
```

| State | World update | Shows | Pause |
|-------|--------------|-------|-------|
| `COUNTDOWN` | animations only (no physics, tanks locked) | the arena and the seconds left | yes |
| `BATTLE` | full simulation | the arena | yes |
| `ROUND_END` | full simulation (explosion plays out, tanks locked) | the round result banner | yes |
| `MATCH_END` | full simulation (effects finish) | the final result and score; logged once; Fire continues to the main menu after `ui.menu.match_end_continue_delay` | no |
| `PAUSED` | nothing: no physics, timers, bonuses or countdowns | the frozen frame and the pause menu | resumes |

Each state also declares which HUD sections it shows (`hud_sections`, a
`HudSection` flag): everything during Countdown and Battle, the match panel
and health during Round End, only the match panel at Match End. Draw
order is world → the state's overlay (countdown, banner) → HUD; Paused draws
the frozen state, then the pause menu on top.

- **Valid transitions are a table** (`BATTLE_STATE_TRANSITIONS`). Anything
  else raises `PhaseTransitionError` before the old state is exited.
  `MATCH_END` has no exits: the match is over, and leaving it means leaving
  the battle scene. `PAUSED → COUNTDOWN` is how Restart resumes: the match
  restarts (`MatchManager.restart`), so the state Paused returns to is
  derived from the fresh round 1.
- **The flow follows the match, it does not duplicate it.** Every flow state
  except Paused is derived from the match and round phases
  (`flow_state_for`), so the two can never disagree. Only Pause is a flow
  state of its own; it remembers which state it froze.
- **Transitions happen at safe points.** A command (a player's menu
  command, `PlayerCommand(player_id, MenuCommand)`) is queued and applied at the start of the next update; a state's own switch
  is applied right after its update. Only the first request of a frame
  counts, so both players pressing Pause together pauses once, and the
  pause menu belongs to that first player. No state is
  switched in the middle of another state's update or render.
- **Lifecycle**: `exit` runs before the next state's `enter`, each exactly
  once. Pause pauses sound effects on `enter` and resumes them on `exit`;
  leaving the scene shuts the machine down, so a paused game never leaves
  sounds frozen. The scene unsubscribes its input listener on exit.
- **One press, one meaning.** While paused, input goes to the pause menu
  only (gameplay is not updated). When Paused exits, and when a battle
  starts, `PlayerInput.suppress_held_buttons()` makes buttons still held
  from the menu read as released until they are let go, so the Fire press
  that chose `RESUME` or `START GAME` does not also fire a shell.

## Match and rounds

```
Match:  INITIALIZING ─start()─▶ PREPARING ─(next update: round 1)─▶ IN_PROGRESS ─(last round finished)─▶ FINISHED
                                                                        │  ▲                              │
                                                 round FINISHED ─(result_duration)─▶ next round   restart() (from any phase)
Round:  PREPARING ─(first update: stage.prepare_round)─▶ COUNTDOWN ─(start_countdown for round 1, else countdown_duration)─▶ PLAYING
        PLAYING ─(referee: one or no player left, judged once per frame)─▶ ENDING ─(ending_duration)─▶ FINISHED
```

| Class | Responsibility | Knows nothing about |
|-------|----------------|---------------------|
| `PhaseMachine` | current phase, the transition table, timed phases (a `Countdown` per phase) | what the phases mean |
| `RoundReferee` | who is still in the round; declares the outcome once | tanks, time |
| `RoundLifecycle` | one round's phases; tells the stage when to reset, start and stop combat | tanks, scores |
| `Scoreboard` | points per player (`points_per_round_win` per win), read-only view, final result | rounds, time |
| `MatchManager` | round count, which countdown a round gets, transition delay, scoring, final result, restart | tanks, physics, drawing |
| `Battlefield` (`RoundStage`) | *how* to reset the world, switch combat on and off, and advance it (`simulate` / `animate`) | rounds, scores |
| Flow states | which world update runs this frame, what is drawn on top, pause | match rules |
| `BattleScene` | builds all of the above, forwards eliminations and the Pause action | match rules, flow rules |

- **Explicit states, one source of truth.** Each phase is an enum member
  and every legal move is listed in a transition table: `PhaseMachine.enter`
  raises `PhaseTransitionError` for anything else (starting a match twice,
  a round started twice). FINISHED rounds have no way out, so a
  round is scored exactly once. "Can players fight?" is
  `MatchManager.is_combat_active`: the match is IN_PROGRESS and its round is
  PLAYING. Entering PLAYING calls `start_combat`, entering ENDING calls
  `stop_combat`; nothing else switches gameplay on or off.
- **Non-blocking time.** All delays are phase countdowns advanced by the
  frame's delta time; there is no `sleep`. A phase left early cancels its
  countdown. The clock restarts on each phase
  change, and at most one phase changes per update, so a long frame cannot
  skip a phase or carry time over into the next one. Tests drive it with
  exact frame times.
- **Simultaneous deaths.** Eliminations are collected during the frame's
  physics steps and judged once, in `MatchManager.update`, which the scene
  calls *after* `Battlefield.update`. Two tanks destroyed in the same frame
  are a draw. Eliminations outside PLAYING are ignored.
- **Scores** live only in the `Scoreboard`, created per match: a round
  restart cannot touch them. Readers get a read-only mapping
  (`MatchManager.scores`); `MatchManager.result` holds the final
  `MatchResult` (winner or draw, scores) once FINISHED. All rounds are
  played even when the match is already decided.
- **Round reset is done by each subsystem** (`Battlefield.prepare_round`):
  old tanks and shells are destroyed and fresh tanks are built by the
  `TankFactory` at the spawn poses checked when the match began (full
  health and ammunition, ready weapon, no velocity, no status effects,
  controls locked); bonuses go with their spawner (a fresh one comes with
  the next fight); `Arena.restore_obstacles` re-creates only the crates and
  barrels that were shot; `GroundDecals.clear` wipes track marks. Walls and
  rocks are never rebuilt. Explosions and smoke are left to finish by
  themselves.
- **Presentation listens.** `MatchManager` reports each finished round
  through `on_round_finished`; the banner and the victory or draw sound
  follow. At the match end `RoundResultBanner.show_final` adds the final
  score. The banner's "next round in" line uses
  `MatchManager.time_until_next_round` and is left out after the last round.
- **Restart**: `MatchManager.restart()` (the pause menu's `RESTART`) stops
  combat if it is running, resets scores and rounds and starts again from
  round 1 with the match-start countdown. The match transition table allows
  PREPARING, IN_PROGRESS and FINISHED → INITIALIZING for it. The scene is
  not rebuilt; round 1's `prepare_round` cleans the world as usual.
- **The PLAYING phase keeps a clock** (`time_in_phase`) though it has no
  countdown, so presentation can time things from the start of the fight
  (`FIGHT!`).

## Bonuses

```
BonusSpawner (round PLAYING only) ── free spot? PhysicsSystem.overlapping
   └─ BonusFactory.create → Bonus (sprite + trigger collider + BonusComponent) → Battlefield.spawn
PhysicsSystem.step → tank overlaps bonus trigger → BonusComponent.on_collision
   │  state AVAILABLE?  BonusEffects.apply(type, tank) used it up?
   │  → state COLLECTED, bonus destroyed (leaves physics and rendering)
   └─ BonusCollected event → CombatEffects → spark + BONUS_PICKUP sound
```

| Bonus | Effect | Repeat pickup | Not used up when |
|-------|--------|---------------|------------------|
| Health | `HealthComponent.heal(amount)`, never above maximum, never revives | — | health is full |
| Speed | timed `MOVEMENT_SPEED` ×1.5 | refreshes the duration | — |
| Shield | timed `DAMAGE_TAKEN` ×0; bubble around the tank | refreshes the duration | — |
| Weapon | `AmmunitionComponent.refill(15)`, never above maximum | — | ammunition is full |

- **One `BonusType` enum plus configuration**, not a class per bonus. The
  four bonuses differ in numbers, sprite and one rule each
  (`BonusEffects`).
- **Bonus state** (`BonusState`): `AVAILABLE` → `COLLECTED` or `EXPIRED`,
  both final. The first eligible overlap wins; the bonus object is
  destroyed at once, so a second tank in the same step, or the next step,
  finds nothing to collect. A bonus a tank cannot use (full health) stays
  and is taken the moment it can be.
- **Two different clocks**: the bonus's *world lifetime* (how long the
  pickup lies in the arena, `BonusComponent`) and the *effect duration*
  (how long a collected speed boost or shield lasts, the tank's
  `StatusEffectsComponent`).
- **Status effects and stat multipliers** (`status/`,
  `StatusEffectsComponent`): an effect is a set of multipliers with a
  duration. Components keep their configured base values and ask for the
  current multiplier each time: movement multiplies top speeds and
  accelerations by `MOVEMENT_SPEED`, health multiplies incoming damage by
  `DAMAGE_TAKEN`. An expired effect is removed, and the value returns to
  normal by itself. Nothing is ever "undone", so nothing can be left
  changed. Different effects multiply; the same effect again refreshes.
- **The shield works on damage, not on collisions**: shells still hit and
  stop on a shielded tank (shown as an obstacle hit, sparks and the impact
  sound), but the hit removes no health.
- **Eligibility is a capability**: only an active object with a
  `StatusEffectsComponent` can collect, so shells, walls and effects never
  do, without `isinstance(Tank)` checks.
- **Spawning** (`BonusSpawner`): one countdown driven by frame time. First
  spawn after `initial_delay`, then every `spawn_interval` while below
  `max_active` (paused while full). After a collection or expiry the next
  spawn waits at least `respawn_delay`. Positions are random within the
  arena minus `edge_margin`, checked against tanks, obstacles, shells and
  bonuses with the collider grown by `clearance`. At most `spawn_attempts`
  spots are tried. Randomness comes from an injected `random.Random`, so
  tests are deterministic.
- **Rounds**: the Battlefield creates a spawner when a round's fight
  starts and drops it when the fight stops, so bonuses only appear while
  the round is PLAYING. When the round is decided, the remaining bonuses
  are removed and every tank's effects are cleared. The next fight gets a
  new spawner (a fresh schedule) and fresh tanks at their base values.

## Arena and levels

```
config/levels/twin_forts.json ── load_level (schema validation, spawns per player)
   ▼
LevelDefinition (pure data: grid, spawns, ground)
   ▼
Arena (one per match, built by the Battlefield)
 ├─ floor: ground texture baked into one surface
 ├─ walls: autotile → WallSegment per row run (drawn)   merge → Wall blocks (collide)
 ├─ obstacles: ObstacleFactory → Obstacle (sprite + box or pixel-mask collider [+ health])
 ├─ bounds: WorldBounds from the level size
 └─ spawn poses, checked with PhysicsSystem.overlapping
         ▼ everything enters the battle through Battlefield.spawn
```

- **Level ≠ Arena ≠ game objects.** `LevelDefinition` is data and knows no
  sprites or physics. `Arena` turns it into objects, the floor and spawn
  poses; it does not simulate, draw objects, or judge rounds. Walls and
  obstacles are ordinary GameObjects, simulated by the PhysicsSystem and
  drawn by the collection like everything else.
- **Autotiling** (`arena/wall_tiles.py`): each wall cell picks its piece
  from its four neighbours (corners, horizontal ends and middles, vertical
  top and bottom halves). Long horizontal walls alternate two middle
  variants; vertical walls are paired into top/bottom halves counted from
  where the run starts. The sheet has no T-junction or crossing pieces;
  those cells use the pillar block. Twin Forts needs none.
- **Drawing and colliding are separate.** Each horizontal run of wall cells
  is pre-rendered into one image (`WallSegment`, Y-sorted by its bottom
  edge). Collision uses greedily merged rectangles (`Wall`): the Twin Forts
  level has 136 wall cells, 52 drawn segments and 17 colliders. Fewer
  seams mean tanks slide along walls without catching on box corners.
- **Obstacles**: crates and barrels are boxes with health; a shell damages
  anything with health and no team, so they needed no new combat code.
  A destroyed obstacle plays `obstacle_destroyed` and frees its cell.
  Rocks are indestructible and use the pixel mask.
- **Spawn points live in the level**, in grid units, so a level stays valid
  if its tile size changes. The shipped level is a mirror image (a test
  checks it), so both players start with the same cover and the same paths.
- **Round restart**: the arena is built once per match and its walls stay.
  Before each round `restore_obstacles` re-creates only the destroyed
  crates and barrels, at their own cells; `populate` refuses to run twice,
  so nothing is ever duplicated.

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
- **Fixed-timestep physics, variable-rate effects.** Movement and collisions
  need determinism; dust, marks and sound only need to look smooth.
- **Static vs dynamic is decided by components.** A collider without a
  rigid body is static. A separate flag could contradict the components.
- **Arcade collision response.** Position correction plus a normal-only
  impulse. No friction or spin, because tanks should slide, not tumble.
- **All-pairs candidate search, once per step.** Measuring the first arena
  showed that pair *bookkeeping*, not collision math, dominated. Filtering
  candidate pairs once per step brought physics from ~7 ms to well under
  1 ms per step. With two moving tanks a spatial grid would add complexity
  for no measurable gain; it is the next step only if many more objects move.
- **Pixel masks only where the outline matters.** Rectangles are exact and
  cheaper for boxy things (walls, crates, barrels, tanks). Only the rock
  pile, whose box would block tanks in mid-air, uses a mask. Both share the
  broad phase and the overlap query.
- **One world layer, sorted by depth.** Fixed layers for "static scenery"
  and "moving objects" cannot show a tank behind a wall. Sorting both by
  where they touch the ground can, and a handful of real layers (ground
  decorations, effects, overlay) still settle what must always be under or
  over everything.
- **Collision events instead of game rules in physics.** The PhysicsSystem
  notifies objects through `on_collision`; damage rules live in combat code.
- **Projectiles are trigger colliders.** They report hits without shoving
  tanks, and move by the same physics integration as everything else.
- **Observer for combat feedback.** The weapon publishes `Shot`, projectiles
  publish `ProjectileImpact`, and health publishes `HealthChanged`. Visual
  and audio effects subscribe, so combat logic never draws or plays sounds.
- **Explicit dependencies for the muzzle flash and weapon sound.** They get the
  weapon in their constructor, so they are subscribed from the first shot.
- **Declared atlas instead of guessing frames.** Uneven sprite sheets cannot
  be sliced reliably by searching for transparent gaps.
- **One audio gateway.** `AudioMixer` is the single place that applies volume
  and mute and picks channels. A second resource system was not needed:
  sounds still come from the ResourceManager cache.
- **Declarative scene music.** Scenes state which track they want, and the
  SceneManager applies it. That avoids restarting music in `update` and
  duplicating transition logic in every scene.
- **Round rules apart from health and physics.** Health reports, destruction
  destroys, the referee decides, the match scores. None of them restarts
  anything by itself, and the rules are tested with plain player ids.
- **One scene per match, not per round.** Earlier, each round was a fresh
  Battle scene, which made resets automatic but could not keep a score and
  rebuilt the walls every round. Now the scene lives for the whole match,
  and between rounds only round-specific things are reset, each by the
  subsystem that owns it.
- **Tanks are rebuilt, not reset field by field.** A destroyed tank has
  already left the world, so it has to be built again anyway. Building the
  survivor again too keeps one code path, and every component starts from
  configuration by construction, so no `reset` method can be forgotten when
  a component is added. The cost is one tank construction per player per
  round (shared images are prepared once by the `TankFactory`).
- **One small `PhaseMachine` for both the match and the round.** Two
  hand-written timers would drift apart; a full state-pattern class per
  phase would be heavy for phases that only wait. A table of transitions and
  timeouts is short and easy to read.
- **Two kinds of state machine, on purpose.** Match and round phases only
  wait and notify, so a table plus a countdown (`PhaseMachine`) is enough.
  Game flow states each update and draw differently, so they are State
  pattern objects (`GameStateMachine`). State objects for the phases would
  add a class per waiting phase; a table for the flow would put
  `if state is ...` branches back into the scene.
- **The flow is derived from the match; Pause is its only own state.** A
  second, independent set of flow transitions could drift from the match
  phases; reading them through `flow_state_for` cannot.
- **Pause by not updating.** Nothing gets an `is_paused` flag: the Paused
  state simply does not advance the world or the match, so every timer,
  countdown, projectile and bonus freezes without knowing pause exists.
- **`RoundStage` is a Protocol.** The round and match depend on three
  methods (`prepare_round`, `start_combat`, `stop_combat`), not on the
  Battlefield class, so their tests use a recording fake and the rounds
  package never imports pygame (an architecture test checks this).
- **The health bar polls instead of subscribing.** It is drawn every frame
  anyway, and reading two numbers needs no subscription to keep in sync or
  release.
- **Base values plus multipliers for temporary changes.** A speed boost
  never writes into the tank's settings; the effective value is computed.
  That makes expiry trivially correct and keeps configuration immutable.
  A general modifier framework (additive modifiers, priorities, stacking
  rules) was left out: two multiplicative stats cover every bonus.
- **No generic `ObjectFactory`.** `Battlefield.spawn` already is the one
  registration point, and per-kind factories (`ProjectileFactory`,
  `EffectFactory`, `BonusFactory`, `TankFactory`) each build one kind of
  object. A generic factory would only add an indirection.
- **Spawn checks reuse the physics query.** Free-spot checks use the same
  colliders and SAT test as the simulation, so a spot that looks free to
  the spawner is free to the physics too.
- **No object pooling for projectiles and effects (yet).** A few objects per
  second do not justify it. Creation goes through factories, so a pool can
  be added there without changing callers.
- **The UI reads, it never writes.** The HUD draws `PlayerStatus` snapshots
  (`Battlefield.player_statuses()`: frozen dataclasses of plain values) and a
  `MatchInfo` built from `MatchManager`. It cannot change a tank or a score,
  and its tests need no tanks at all. Menus do not act either: they return a
  request (`MainMenuRequest`, `PauseChoice`) and the scene or flow state
  carries it out through the existing systems (`MatchManager.restart`,
  `SceneId`, `request_quit`).
- **View model apart from drawing.** `player_view`, `match_texts` and
  `hud_layout` are pure functions (what to show, where); `Hud.render` only
  draws their results. The rules ("low health", "EMPTY", seconds left) are
  tested without a surface.
- **HUD sections as a flag per flow state.** Each state lists what it shows
  (`HudSection.MATCH | HudSection.HEALTH`) instead of the HUD asking which
  state is active, so a new state cannot be forgotten in a HUD `if` chain.
- **Menu logic without pygame.** `Menu` holds items, the selection and the
  wrap-around and returns a response for each `MenuCommand`. The main menu,
  its settings page and the pause menu reuse it, with `MenuView` drawing any
  of them. A general widget toolkit (containers, focus trees, mouse) was not
  needed for three button columns.
- **Menu commands are translated from existing actions.** Menus read the
  players' own `MOVE`, `ROTATE`, `SHOOT` and `PAUSE` through
  `MenuInputTranslator`, so every binding and both devices work in menus
  with no second keymap. Axes are edge-triggered with hysteresis, so a held
  stick moves once.
- **One owner per pause.** The first player to press Pause in a frame owns
  the pause menu; the other player's commands are ignored until it closes.
  Two players steering one cursor would fight each other.
- **Held buttons are suppressed across UI → gameplay hand-overs** rather than
  giving gameplay a "menu was just used" flag: the input layer already knows
  which buttons are physically held.
- **Text is cached, bounded.** `TextCache` keeps rendered strings (at most
  256), so a HUD that redraws the same numbers every frame renders each
  string once.
