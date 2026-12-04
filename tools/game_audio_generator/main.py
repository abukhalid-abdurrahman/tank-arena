"""Command-line interface."""
from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

import numpy as np

from audio_engine.audio_config import AudioConfig
from audio_engine.engine import DEFAULT_SEED, AudioEngine
from audio_engine.exporter import read_wav
from audio_engine.preview import build_preview
from audio_engine.validation import loop_seam_ratio, validate
from core.exceptions import AudioGeneratorError, ParameterError
from presets.default_presets import preset_names

PROJECT_DIR = Path(__file__).resolve().parent


def build_parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--sample-rate", type=int, default=44_100)
    common.add_argument("--channels", type=int, choices=(1, 2), help="default: native layout of the sound")
    common.add_argument("--volume", type=float, default=1.0, help="output volume 0..1")

    parser = argparse.ArgumentParser(description="Procedural game audio generator")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("list", help="list all sounds")
    info = commands.add_parser("info", help="show parameters and presets of a sound")
    info.add_argument("sound")

    one = commands.add_parser("generate", parents=[common], help="generate one sound")
    one.add_argument("sound")
    one.add_argument("--output", type=Path)
    one.add_argument("--seed", type=int, default=DEFAULT_SEED)
    one.add_argument("--preset", default="default")
    one.add_argument("--duration", type=float)
    one.add_argument("--param", action="append", default=[], metavar="NAME=VALUE")

    for name, folder, text in (("generate-all", "output", "generate every sound"),
                               ("preview", "output/preview", "build a listening page and a showreel")):
        sub = commands.add_parser(name, parents=[common], help=text)
        sub.add_argument("--output-dir", type=Path, default=PROJECT_DIR / folder)
        sub.add_argument("--seed", type=int, default=DEFAULT_SEED)

    verify = commands.add_parser("verify", help="check WAV files in a directory")
    verify.add_argument("directory", type=Path, nargs="?", default=PROJECT_DIR / "output")
    return parser


def parse_params(pairs: Sequence[str]) -> dict[str, str]:
    result = {}
    for pair in pairs:
        name, separator, value = pair.partition("=")
        if not separator or not name:
            raise ParameterError(f"--param needs NAME=VALUE, got '{pair}'")
        result[name] = value
    return result


def verify_directory(engine: AudioEngine, directory: Path) -> int:
    files = sorted(directory.glob("*.wav"))
    if not files:
        print(f"No WAV files in {directory}", file=sys.stderr)
        return 1
    print(f"{'file':<24}{'seconds':>8}{'Hz':>7}{'ch':>4}{'peak dBFS':>11}{'RMS dBFS':>10}{'loop seam':>11}")
    failed = 0
    for path in files:
        try:
            audio = read_wav(path)
            validate(audio)
        except AudioGeneratorError as error:
            print(f"{path.name:<24} FAILED: {error}")
            failed += 1
            continue
        peak = 20 * np.log10(audio.peak)
        rms = 20 * np.log10(np.sqrt(np.mean(audio.samples ** 2)))
        seam = "-"
        if path.stem in engine.available_sounds() and engine.registry.get(path.stem).loopable:
            ratio = loop_seam_ratio(audio)
            seam = f"{ratio:.2f}"
            failed += ratio > 1.5
        print(f"{path.name:<24}{audio.duration:>8.2f}{audio.sample_rate:>7}{audio.channels:>4}"
              f"{peak:>11.2f}{rms:>10.2f}{seam:>11}")
    return 1 if failed else 0


def run(args: argparse.Namespace) -> int:
    if args.command in ("list", "info", "verify"):
        engine = AudioEngine()
    else:
        engine = AudioEngine(AudioConfig(sample_rate=args.sample_rate, channels=args.channels, volume=args.volume))

    if args.command == "list":
        for sound in engine.registry:
            loop = "loop" if sound.loopable else ""
            print(f"{sound.sound_id:<20}{sound.category:<10}{loop:<6}{sound.description}")
    elif args.command == "info":
        sound = engine.registry.get(args.sound)
        print(sound.description)
        print("\n".join(f"  {p.describe()}" for p in sound.PARAMETERS))
        print("Presets:", ", ".join(preset_names(args.sound)))
    elif args.command == "generate":
        parameters: dict[str, object] = dict(parse_params(args.param))
        if args.duration is not None:
            parameters["duration"] = args.duration
        output = args.output or PROJECT_DIR / "output" / f"{args.sound}.wav"
        result = engine.generate(args.sound, output, parameters, args.seed, args.preset)
        print(f"{result.path}  ({result.buffer.duration:.2f} s, seed {result.seed})")
    elif args.command == "generate-all":
        for result in engine.generate_all(args.output_dir, args.seed):
            print(f"{result.path}  ({result.buffer.duration:.2f} s)")
    elif args.command == "preview":
        print(f"Open {build_preview(engine, args.output_dir, args.seed)}")
    elif args.command == "verify":
        return verify_directory(engine, args.directory)
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return run(args)
    except AudioGeneratorError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
