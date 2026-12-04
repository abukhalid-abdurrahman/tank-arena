# Game Audio Generator

Procedural sound effects and music for a 2D top-down tank battle game (Python + Pygame).
Every sound is synthesised from code; no samples or external audio assets are used.

## Installation

Requires Python 3.11+.

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python main.py generate-all        # writes output/*.wav
```

| Dependency | Why |
|---|---|
| NumPy | all sample arithmetic |
| SciPy | fast Butterworth filters, FFT convolution (reverb), compressor smoothing; pure-Python loops would be far slower |
| pytest | tests |
| pygame / pygame-ce (optional) | playback in your game; enables the Pygame loading tests |

WAV files are written with the standard `wave` module.

## Architecture

```text
main.py (CLI)
   |
AudioEngine ---- SoundRegistry ---- sounds/*  (one class per file)
   |                                   |
   |                                   +--> synthesis/*  (pure DSP functions)
   +-- Renderer: context -> generate -> cleanup -> master effects -> normalize -> fade -> validate
   +-- Mixer:    combines finished buffers (gain, offset, pan)
   +-- WavExporter: float -> PCM -> .wav
```

| Package | Responsibility |
|---|---|
| `core` | `SoundGenerator` base class, `GenerationContext`, parameter validation, registry, exceptions |
| `synthesis` | oscillators, noise, envelopes, filters, modulation, dynamics, delay/reverb, instruments, music theory |
| `effects` | configurable effect objects for master chains, wrapping `synthesis` |
| `audio_engine` | configuration, buffer, renderer, mixer, validation, export, engine, preview |
| `sounds` | the sound classes; `sounds/music` also holds the composer |
| `presets` | named parameter sets |

Dependencies point one way: `sounds` use `core`, `synthesis` and `effects`; they never import
each other's classes or touch files.

## How generation works

1. The engine looks up the sound by id and merges preset and explicit parameters.
2. The generator validates them against its declared `PARAMETERS`.
3. It receives an immutable `GenerationContext` (sample rate, seed, parameters).
4. It returns float samples, `(frames,)` or `(frames, 2)`, at any level.
5. The renderer removes sub-sonic content, applies master effects, normalizes to the sound's
   `level_db`, applies output volume and validates. One-shots get short edge fades.
   Loops are processed periodically and get **no** fades, so the seam stays continuous.
6. The exporter converts to PCM and writes atomically.

**Determinism:** `context.rng("layer")` gives an independent stream derived from `(seed, label)`.
The same seed, parameters, sample rate and library versions give identical samples.
`generate` and `generate-all` default to seed 1234. In the Python API, `seed=None` picks a
random seed and reports it in the result.

## Command line

```bash
python main.py list
python main.py info explosion                    # parameters and presets
python main.py generate tank_shooting
python main.py generate explosion --output output/explosion.wav --seed 42
python main.py generate explosion --param intensity=0.9 --param pitch=0.7 --duration 1.5
python main.py generate tank_shooting --preset heavy
python main.py generate background_music --duration 60 --seed 42
python main.py generate-all --output-dir output --channels 2 --volume 0.8
python main.py preview                           # output/preview/index.html + showreel.wav
python main.py verify output                     # levels and loop seams
```

`--sample-rate`, `--channels` and `--volume` work with `generate`, `generate-all` and `preview`.
Default output paths are relative to the project folder; paths you pass are relative to the
current directory.

## Python API

```python
from audio_engine.audio_config import AudioConfig
from audio_engine.engine import AudioEngine
from audio_engine.mixer import Layer
from effects import Reverb

engine = AudioEngine(AudioConfig(sample_rate=44_100, volume=0.9))
engine.generate("explosion", "output/explosion.wav",
                parameters={"duration": 1.5, "intensity": 0.9, "pitch": 0.7}, seed=42)
engine.generate_all(output_dir="output/")

# Several variants of one effect, so repeated hits do not sound identical
for seed in range(4):
    engine.generate("projectile_impact", f"output/impact_{seed}.wav", seed=seed)

# Layering
shot = engine.render("tank_shooting", seed=1).buffer
hit = engine.render("explosion", seed=2).buffer
engine.mix([Layer(shot), Layer(hit, offset=0.35, gain_db=-3, pan=0.4)], "output/combo.wav")

# A master effect on everything this engine renders
hall = AudioEngine(master_effects=[Reverb(decay=1.2, mix=0.25)])
hall.generate("victory", "output/victory_hall.wav", seed=1)
```

## Parameters

All effects accept `duration` (seconds), `intensity` (0..1) and `pitch` (0.25..4).
Extra ones: `tank_engine.rpm` (cylinder firing rate in Hz), `tank_movement.link_rate`
(track hits per second), `wall_collision.resonance`. Unknown names, wrong types and
out-of-range values raise `ParameterError`.

Presets: `explosion` (small, huge), `tank_shooting` (light, heavy), `tank_engine`
(idle, revving), `background_music` (battle, tension, march, menu).
Add more in `presets/default_presets.py`; explicit parameters override preset values.

## Music

Parameters: `bpm`, `key`, `scale` (major, minor, dorian, phrygian, mixolydian,
harmonic_minor), `duration`, `lead_instrument`, `bass_instrument`, `arp_instrument`, and
`lead_volume`, `bass_volume`, `arp_volume`, `pad_volume`, `drum_volume`.

The composer builds an AABA form of 4-bar sections from chord progressions, rhythm motifs
and chord tones on strong beats. A loop holds a whole number of bars, so the tempo is
adjusted slightly to match the requested duration exactly. The default (32 bars at 140 BPM)
is about 54.86 s. If you change `bpm` and want that exact tempo, set
`duration = bars * 240 / bpm`. Note tails wrap to the start of the loop.

New music preset:

```python
# presets/default_presets.py, inside PRESETS["background_music"]
"boss": {"bpm": 160, "key": "F#", "scale": "harmonic_minor",
         "lead_instrument": "brass", "drum_volume": 1.0, "duration": 48.0},
```

New instrument: add an `Instrument(...)` to `INSTRUMENTS` in `synthesis/instruments.py`
and its name to `LEADS`, `BASSES` or `ARPS` in `background_music.py`.

## Adding a sound

Create a file anywhere under `sounds/`, for example `sounds/combat/mine_beep.py`.
It is discovered automatically; the engine does not change.

```python
import numpy as np

from core.generation_context import GenerationContext
from core.sound_generator import SoundGenerator, standard_parameters
from synthesis import envelopes, noise, oscillators


class MineBeepSound(SoundGenerator):
    sound_id = "mine_beep"
    description = "Armed mine warning"
    category = "combat"
    level_db = -8.0
    PARAMETERS = standard_parameters(0.25)

    def generate(self, context: GenerationContext) -> np.ndarray:
        n, rate = context.length, context.sample_rate
        tone = oscillators.square(1400 * context.number("pitch"), n, rate, duty=0.3)
        click = noise.band(n, rate, context.rng("click"), 2000, 6000)
        click *= envelopes.exponential_decay(n, rate, 0.003)
        env = envelopes.adsr(n, rate, 0.003, 0.05, 0.5, 0.1)
        return 0.7 * tone * env + context.number("intensity") * 0.3 * click
```

For a loop set `loopable = True` and make the signal periodic: use `loop_frequency`,
`add_wrapped`, `noise.periodic_band` and `circular_band`.

## Adding a synthesis component

Add a pure function to the matching `synthesis` module: arrays and sample rate in, a new
array out, randomness only through a passed `np.random.Generator`. To use it in a master
chain, add a small dataclass in `effects/` with `process(x, sample_rate)`.

## Using the files in Pygame

```python
import pygame

pygame.mixer.pre_init(44100, -16, 2, 512)   # before pygame.init(); small buffer = low latency
pygame.init()
pygame.mixer.set_num_channels(32)

shot = pygame.mixer.Sound("output/tank_shooting.wav")
engine_loop = pygame.mixer.Sound("output/tank_engine.wav")
tracks_loop = pygame.mixer.Sound("output/tank_movement.wav")

pygame.mixer.set_reserved(2)                # keep loop channels from being stolen
engine_channel, track_channel = pygame.mixer.Channel(0), pygame.mixer.Channel(1)
engine_channel.play(engine_loop, loops=-1)

pygame.mixer.music.load("output/background_music.wav")
pygame.mixer.music.set_volume(0.5)
pygame.mixer.music.play(loops=-1)

def set_moving(moving: bool) -> None:
    if moving and not track_channel.get_busy():
        track_channel.play(tracks_loop, loops=-1, fade_ms=80)
    elif not moving and track_channel.get_busy():
        track_channel.fadeout(150)

shot.play()
```

If `pip install pygame` has no wheel for your Python version, use `pip install pygame-ce`.

## Testing and listening

```bash
python -m pytest
python main.py preview     # then open output/preview/index.html
```

The tests cover validity, duration, format, reproducibility, seed variation, parameter
limits, loop boundaries, WAV round trips and Pygame loading (skipped without Pygame).
They cannot judge how a sound *feels*; use the preview page for that.

## Known limitations

- Sound design was tuned by measurement (levels, spectra, seams), not by ear.
- Engine, cannon, explosion and wall hits are bass heavy; small speakers lose weight.
- Levels are peak normalized, not loudness (LUFS) normalized. Balance volumes in game.
- Only 8/16-bit PCM, no OGG. The 55 s stereo music file is about 9.7 MB.
- Spatial effects are simple; most effects are mono (pan them in the game).
- Filters in loops are applied in the frequency domain; very long loops use more memory.
- Pitch is a frequency multiplier on tonal layers; some noise layers do not follow it.
- The composer has one form (AABA), 4/4 time and a small set of patterns.
- Short effects stretched far beyond their default duration may have quiet or empty tails.
