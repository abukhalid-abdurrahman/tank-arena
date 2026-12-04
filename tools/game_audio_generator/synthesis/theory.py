"""Minimal music theory: keys, scales and note frequencies."""
from types import MappingProxyType

KEYS = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")

SCALES = MappingProxyType({
    "major": (0, 2, 4, 5, 7, 9, 11),
    "minor": (0, 2, 3, 5, 7, 8, 10),
    "dorian": (0, 2, 3, 5, 7, 9, 10),
    "phrygian": (0, 1, 3, 5, 7, 8, 10),
    "mixolydian": (0, 2, 4, 5, 7, 9, 10),
    "harmonic_minor": (0, 2, 3, 5, 7, 8, 11),
})


def midi_to_frequency(note: float) -> float:
    return 440.0 * 2 ** ((note - 69) / 12)


def degree_to_midi(degree: int, key: str, scale: str, octave: int) -> int:
    """Scale degree (0 = tonic, may be negative or above 6) to a MIDI note number."""
    steps = SCALES[scale]
    shift, index = divmod(degree, len(steps))
    return 12 * (octave + 1 + shift) + KEYS.index(key) + steps[index]
