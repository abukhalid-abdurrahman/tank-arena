"""Rule-based composition: it produces note events, not audio."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

STEPS_PER_BAR = 16
PROGRESSIONS = {  # chord roots as scale degrees; the last chord leads back to the first
    "A": ((0, 5, 6, 4), (0, 3, 5, 4), (0, 6, 5, 6)),
    "B": ((3, 4, 0, 0), (5, 6, 0, 4), (3, 6, 5, 4)),
}
RHYTHMS = (  # (step, length in steps) inside one bar
    ((0, 3), (3, 3), (6, 2), (8, 4), (12, 2), (14, 2)),
    ((0, 4), (4, 2), (6, 2), (10, 2), (12, 4)),
    ((0, 2), (2, 2), (4, 4), (8, 3), (11, 3), (14, 2)),
    ((0, 6), (6, 2), (8, 2), (10, 2), (12, 4)),
)
BASS_PATTERNS = (  # (step, chord offset in scale degrees)
    ((0, 0), (2, 0), (4, 7), (6, 0), (8, 0), (10, 0), (12, 7), (14, 4)),
    ((0, 0), (3, 0), (6, 7), (8, 0), (10, 4), (12, 0), (14, 7)),
)
SECTION_FORM = ("A", "A", "B", "A")
BARS_PER_SECTION = 4


@dataclass(frozen=True)
class Event:
    part: str
    step: int
    length: int
    degree: int
    velocity: float = 1.0


class Composer:
    """Builds an AABA form. Section A always repeats the same melody, so it is memorable."""

    def __init__(self, rng: np.random.Generator) -> None:
        self._progressions = {name: options[rng.integers(len(options))] for name, options in PROGRESSIONS.items()}
        self._bass = {name: BASS_PATTERNS[rng.integers(len(BASS_PATTERNS))] for name in PROGRESSIONS}
        self._melodies = {name: self._write_melody(rng, self._progressions[name], 7 if name == "B" else 4)
                          for name in PROGRESSIONS}

    def _write_melody(self, rng: np.random.Generator, chords: tuple[int, ...], centre: int) -> list[list[Event]]:
        first, second = rng.choice(len(RHYTHMS), size=2, replace=False)
        rhythms = (first, second, first, second)  # question / answer motif
        current = centre
        bars = []
        contour: list[int] = []
        for bar, chord in enumerate(chords):
            notes = []
            for index, (step, length) in enumerate(RHYTHMS[rhythms[bar]]):
                if bar == 2 and index < len(contour):  # restate the motif over the new chord
                    wanted = contour[index]
                else:
                    wanted = current + int(rng.choice((-2, -1, 1, 2, 3), p=(.18, .3, .3, .15, .07)))
                if step % 4 == 0:  # strong beats use chord tones
                    tones = [chord + t + 7 * o for o in (-1, 0, 1, 2) for t in (0, 2, 4)]
                    wanted = min(tones, key=lambda t: abs(t - wanted))
                current = int(np.clip(wanted, centre - 4, centre + 7))
                if step % 4 == 0 and (current - chord) % 7 not in (0, 2, 4):
                    current = min((chord + t + 7 * o for o in (0, 1) for t in (0, 2, 4)),
                                  key=lambda t: abs(t - current))
                if bar == 0:
                    contour.append(current)
                notes.append(Event("lead", step, length, current))
            bars.append(notes)
        return bars

    def bar(self, index: int, total: int) -> list[Event]:
        """Events of one bar. Steps are relative to the bar."""
        section_index = index // BARS_PER_SECTION
        name = SECTION_FORM[section_index % len(SECTION_FORM)]
        position = index % BARS_PER_SECTION
        chord = self._progressions[name][position]
        last = index == total - 1
        if last and total > 1:
            chord = 4  # dominant: pulls the ear back to the loop start

        events: list[Event] = []
        if not last or total == 1:
            events += self._melodies[name][position]
        else:
            events += [Event("lead", s, 2, 4 + d) for s, d in ((0, 0), (2, 2), (4, 4), (8, 2), (12, 1), (14, 2))]
        events += [Event("bass", step, 2, chord + offset) for step, offset in self._bass[name]]
        shape = (0, 2, 4, 7, 4, 2) if name == "A" else (7, 4, 2, 0, 2, 4)
        events += [Event("arp", step, 1, chord + shape[step % len(shape)], 1.0 if step % 4 == 0 else 0.7)
                   for step in range(STEPS_PER_BAR)]
        events += [Event("pad", 0, STEPS_PER_BAR, chord + t) for t in (0, 2, 4)]

        kicks = (0, 8, 10) if name == "A" else (0, 6, 8, 14)
        events += [Event("kick", s, 1, 0) for s in kicks]
        events += [Event("snare", s, 1, 0) for s in (4, 12)]
        events += [Event("hat", s, 1, 0, 1.0 if s % 4 == 2 else 0.55) for s in range(0, STEPS_PER_BAR, 2)]
        if position == BARS_PER_SECTION - 1 or last:
            events += [Event("snare", s, 1, 0, v) for s, v in ((13, .45), (14, .65), (15, .85))]
        return events
