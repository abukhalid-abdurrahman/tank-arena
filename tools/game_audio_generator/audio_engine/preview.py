"""Build material for manual listening."""
from __future__ import annotations

import html
import os
from pathlib import Path

import numpy as np

from audio_engine.audio_buffer import AudioBuffer
from audio_engine.engine import AudioEngine
from audio_engine.mixer import Layer

LOOP_REPEATS = 3
GAP_SECONDS = 0.6


def build_preview(engine: AudioEngine, output_dir: str | os.PathLike[str], seed: int) -> Path:
    """Write every sound, 3x repeated loops, a showreel and an HTML page with players."""
    directory = Path(output_dir)
    rows, reel, clock = [], [], 0.0
    for result in engine.generate_all(directory, seed):
        sound = engine.registry.get(result.sound)
        shown, clip = f"{result.sound}.wav", result.buffer
        if sound.loopable:
            clip = AudioBuffer(np.concatenate([clip.samples] * LOOP_REPEATS), clip.sample_rate)
            shown = f"{result.sound}_loop_x{LOOP_REPEATS}.wav"
            engine.exporter.export(clip, directory / shown)
        # The showreel uses short excerpts of the music.
        limit = int(20 * clip.sample_rate)
        excerpt = result.buffer if result.sound == "background_music" else clip
        data = excerpt.samples[:limit].copy()
        tail = min(len(data), int(0.05 * clip.sample_rate))
        data[-tail:] *= np.linspace(1, 0, tail)[:, None]
        reel.append(Layer(AudioBuffer(data, clip.sample_rate), offset=clock))
        rows.append(f"<tr><td>{clock:6.1f}s</td><td><b>{html.escape(result.sound)}</b><br>"
                    f"{html.escape(sound.description)}</td>"
                    f"<td><audio controls preload='none' src='{shown}'></audio></td></tr>")
        clock += len(data) / clip.sample_rate + GAP_SECONDS
    engine.mix(reel, directory / "showreel.wav")
    page = directory / "index.html"
    page.write_text(
        "<!doctype html><meta charset='utf-8'><title>Audio preview</title>"
        "<style>body{font-family:sans-serif;max-width:60em;margin:2em auto}td{padding:6px 12px}</style>"
        f"<h1>Audio preview (seed {seed})</h1><p>Showreel: <audio controls src='showreel.wav'></audio></p>"
        f"<table><tr><th>In showreel</th><th>Sound</th><th>Player</th></tr>{''.join(rows)}</table>",
        encoding="utf-8")
    return page
