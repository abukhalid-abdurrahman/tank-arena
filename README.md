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
- Two configurable player tanks (Player 1 blue, Player 2 red) spawned in the
  Battle scene.
- Input system: keyboard and DualSense controllers, logical actions and
  normalized axes per player, configurable device assignment and bindings.
- Physics: a generic `PhysicsSystem` with oriented-box colliders (SAT),
  collision layers, static and dynamic bodies, sliding collision response
  and world bounds, run on a fixed timestep.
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
- Rounds: the last tank standing wins (both destroyed in the same frame is a
  draw). Controls lock, the explosion plays out, the result (`PLAYER 1 WINS`,
  `PLAYER 2 WINS` or `DRAW`) is shown with a countdown and a victory or draw
  jingle, and the next round starts automatically from a clean state. There
  is no match score or best-of-N.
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
│   └── settings.json       # adjustable game parameters
├── src/
│   ├── main.py             # entry point and game loop
│   ├── paths.py            # project-relative filesystem locations
│   ├── strings.py          # UI text and message templates
│   ├── window.py           # window creation
│   ├── settings/           # settings schema + validating loader
│   ├── resources/          # asset catalog, cache, resource manager, preloader, icon loader
│   ├── scenes/             # Scene base class, SceneId, SceneManager, one file per scene
│   ├── math_utils.py       # move_towards, sign
│   ├── game_objects/       # GameObject, GameObjectCollection, Tank, Projectile and their factories
│   ├── components/         # transform, sprite, audio, physics, movement, combat and effect components
│   ├── physics/            # shapes, SAT detection, response, layers, world bounds, fixed timestep, PhysicsSystem
│   ├── audio/              # AudioMixer (sound effects, loops, music, volumes, mute), mute hotkey
│   ├── combat/             # cooldown, muzzle pose, launch contract, impact event, damage eligibility
│   ├── rounds/             # RoundReferee (who won), RoundLifecycle (round phases and timing)
│   ├── effects/            # animation clips/player, effect factory, combat effects, particles, ground decals
│   ├── input_system/       # actions, axis math, devices, sources, PlayerInput, InputSystem
│   └── ui/                 # colors, image scaling, text rendering, dots animation, round result banner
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
| `battle.tank.mass`             | float | 1.0 | > 0 (relative; equal masses push each other equally) |
| `battle.players`               | list  | 2 players | exactly 2 entries, unique `player_id` |
| `battle.players[i].player_id`  | int   | 1, 2 | ≥ 1 |
| `battle.players[i].tank_sprite` | sprite name | `BLUE_TANK`, `RED_TANK` | any `SpriteId` member name |
| `battle.players[i].spawn_position` | `{x, y}` | (160, 360), (1120, 360) | ≥ 0, world pixels, tank center |
| `battle.players[i].initial_direction_degrees` | float | 90, 270 | 0 – 360 |

Directions are in degrees, clockwise, with 0 = facing up (90 = right, 270 = left).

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
| `collider.layer` / `.mask` | `TANK` / `[TANK, OBSTACLE, BOUNDARY, PROJECTILE]` | what the tank is, what it collides with (`CollisionLayer` names) |
| `max_health` | 100 | hit points; every round starts at full health |
| `health_bar.width` / `height` / `border` | 56 / 7 / 1 | bar size in screen pixels (not scaled with the tank) |
| `health_bar.offset` | 48 | px from the tank center straight up the screen to the bar center |
| `health_bar.low_health_fraction` | 0.3 | at or below this share of health the bar turns red |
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
(anything else, sound `PROJECTILE_IMPACT`) and `tank_destroyed` (large smoke
and explosion, sound `EXPLOSION`) are *effect bursts*. Each lists which
effects to spawn, drawn in order (`EffectId` names), and which `sound` to play.

### Rounds (`battle.rounds` section)

| Setting | Default | Meaning |
|---------|---------|---------|
| `ending_duration` | 1.5 | seconds from the deciding hit until the result appears (explosion plays out, survivor rolls to a stop) |
| `result_duration` | 3.0 | seconds the result is shown before the next round starts |
| `victory_sound` / `draw_sound` | `VICTORY` / `DEFEAT` | `SoundId` played when the result appears |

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
  where the loading screen leads; change it to `SceneId.MAIN_MENU` when the
  menu is ready.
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
  / `update` / `render` (per frame) while active → `on_destroy`.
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
BattleScene.update(dt)
 ├─ FixedTimestep.advance(dt) → N steps of 1/update_rate_hz (capped at max_substeps)
 │    for each step:
 │      game_objects.fixed_update(step)   ← TankMovementComponent sets velocity
 │      physics.step(step)                ← integrate, then resolve collisions + bounds
 └─ game_objects.update(dt)               ← effects, sound
```

- **Generic**: `PhysicsSystem` works only with transform, rigid body and
  collider components. It never imports tanks, input, scenes or rendering
  (an architecture test checks this).
- **Detection**: colliders are oriented rectangles. A cheap axis-aligned box
  test rejects far pairs, then the Separating Axis Theorem gives the exact
  answer plus a contact normal and penetration depth.
- **Layers**: each collider has a `layer` and a `mask`. A pair collides only
  if each one's mask contains the other's layer.
- **Response**: overlapping bodies are pushed apart along the normal, split
  by inverse mass (a static body never moves). Then only the velocity *into*
  the surface is removed, so a tank hitting a wall at an angle slides along
  it. `restitution` 0 means no bounce.
- **World bounds**: the scene passes its size to `WorldBounds`. The rotated
  collider's bounding box must stay inside, so no part of the hull leaves
  the screen. Bodies stop or slide along the edge and never bounce.
- **Fixed timestep**: physics always advances in equal steps, so motion and
  collisions are identical at 30 or 240 FPS, and a long frame cannot make a
  tank tunnel through another.
- **Triggers and collision events**: a collider created with
  `is_trigger=True` is detected and reported but never pushed apart. After
  each step, every contact is sent to both objects as a `CollisionEvent`
  (other object, normal, depth, estimated contact point) through
  `Component.on_collision`. Physics reports *who touched whom*; components
  decide what it means. Objects destroyed by a collision leave the
  simulation in the same step.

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
  its health bar disappears with it. The Battle scene forwards `Destroyed`
  to `CombatEffects` (explosion) and to the round (elimination).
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

## Rounds

```
FIGHTING ──(referee: one or no player left, judged once per frame)──▶ ENDING
ENDING   ──(ending_duration)──▶ RESULT ──(result_duration)──▶ FINISHED → next round
```

- **`RoundReferee`** knows only player ids. `eliminate(player_id)` records
  a knock-out; `resolve()` declares the outcome (winner or draw) exactly
  once. Eliminations are collected during the frame's physics steps and
  judged after them, so two tanks destroyed in the same frame are a draw.
- **`RoundLifecycle`** is a small state machine (`RoundPhase` enum, timed
  phases declared in a table). `update` returns the phase just entered; it
  never touches tanks, sound or the screen.
- **`BattleScene`** reacts to phases through a table: ENDING locks every
  tank's controls (`Tank.lock_controls`: no steering or shooting; the tank
  coasts to a stop) and removes shells still in flight, so nobody can be hurt
  any more. RESULT shows `RoundResultBanner` (`round_result.png`, text in
  Press Start 2P, a countdown) and plays the victory or draw sound. FINISHED
  returns `SceneId.BATTLE`.
- **Restart = a fresh Battle scene.** The SceneManager already builds every
  scene from its factory, and `on_exit` destroys the old round's objects:
  shells, effects, engine loops and subscriptions go with them. Health,
  ammunition, cooldowns, positions and track marks all start from
  configuration again, and no list of fields to reset can go stale. The
  music keeps playing because both scenes declare the same track.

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
- **All-pairs collision checks.** O(n²) is negligible for two tanks and a few
  obstacles. A spatial grid would only be worth it once measurements show
  a need.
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
  destroys, the referee decides, the scene reacts. None of them restarts
  anything by itself, and the rules are tested with plain player ids.
- **Restart by rebuilding the scene, not by resetting fields.** Re-entering
  Battle costs a few milliseconds of setup (shared effect images are rebuilt)
  but guarantees a clean round. Resetting each system by hand would be
  faster, but every new feature would add one more thing to remember to
  reset.
- **The health bar polls instead of subscribing.** It is drawn every frame
  anyway, and reading two numbers needs no subscription to keep in sync or
  release.
- **No object pooling for projectiles and effects (yet).** A few objects per
  second do not justify it. Creation goes through factories, so a pool can
  be added there without changing callers.
