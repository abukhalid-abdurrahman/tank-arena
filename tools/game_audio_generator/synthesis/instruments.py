"""Playable synth voices shared by jingles and music."""
from __future__ import annotations

from dataclasses import dataclass
from types import MappingProxyType

import numpy as np

from synthesis import envelopes, filters, modulation, noise, oscillators


@dataclass(frozen=True)
class Instrument:
    waveform: str
    duty: float = 0.5
    attack: float = 0.005
    decay: float = 0.08
    sustain: float = 0.6
    release: float = 0.05
    cutoff: float = 6000.0
    detune: float = 0.0
    vibrato_depth: float = 0.0
    sub: float = 0.0

    def play(self, frequency: float, seconds: float, sample_rate: int) -> np.ndarray:
        """Render one note. The release is included in ``seconds``."""
        n = max(2, int(round(seconds * sample_rate)))
        curve: float | np.ndarray = frequency
        if self.vibrato_depth:
            curve = modulation.vibrato(frequency, n, sample_rate, 5.5, self.vibrato_depth, delay=0.15)
        tone = self._wave(curve, n, sample_rate)
        if self.detune:
            tone = 0.6 * (tone + self._wave(curve * (1 + self.detune), n, sample_rate))
        if self.sub:
            tone = tone + self.sub * oscillators.sine(frequency / 2, n, sample_rate)
        tone = filters.low_pass(tone, sample_rate, self.cutoff)
        return tone * envelopes.adsr(n, sample_rate, self.attack, self.decay, self.sustain, self.release)

    def _wave(self, frequency, n: int, sample_rate: int) -> np.ndarray:
        if self.waveform == "square":
            return oscillators.square(frequency, n, sample_rate, duty=self.duty)
        if self.waveform == "saw":
            return oscillators.sawtooth(frequency, n, sample_rate)
        if self.waveform == "triangle":
            return oscillators.triangle(frequency, n, sample_rate)
        if self.waveform == "sine":
            return oscillators.sine(frequency, n, sample_rate)
        if self.waveform == "bell":
            index = 2.5 * np.exp(-np.arange(n) / sample_rate / 0.12)
            return modulation.fm(frequency, 3.0, index, n, sample_rate)
        raise ValueError(f"Unknown waveform {self.waveform}")


INSTRUMENTS = MappingProxyType({
    "pulse_lead": Instrument("square", duty=0.25, sustain=0.55, detune=0.004, vibrato_depth=0.008, cutoff=5500),
    "square_lead": Instrument("square", sustain=0.5, vibrato_depth=0.007, cutoff=4800),
    "triangle_lead": Instrument("triangle", sustain=0.75, vibrato_depth=0.01, cutoff=7000),
    "brass": Instrument("saw", attack=0.025, sustain=0.7, detune=0.006, cutoff=3200),
    "synth_bass": Instrument("saw", decay=0.1, sustain=0.5, release=0.03, cutoff=750, sub=0.8),
    "triangle_bass": Instrument("triangle", sustain=0.8, release=0.03, cutoff=2000, sub=0.3),
    "chip_arp": Instrument("square", duty=0.125, decay=0.05, sustain=0.25, release=0.03, cutoff=4200),
    "pad": Instrument("saw", attack=0.12, decay=0.3, sustain=0.7, release=0.25, detune=0.008, cutoff=1500),
    "bell": Instrument("bell", attack=0.002, decay=0.15, sustain=0.3, release=0.2, cutoff=11000),
})


def kick(sample_rate: int) -> np.ndarray:
    n = int(0.16 * sample_rate)
    body = oscillators.sine(oscillators.sweep(150, 45, n, 4), n, sample_rate)
    return envelopes.fade(body * envelopes.attack_decay(n, sample_rate, 0.002, 0.055), sample_rate, fade_out=0.02)


def snare(sample_rate: int, rng: np.random.Generator) -> np.ndarray:
    n = int(0.17 * sample_rate)
    rattle = noise.band(n, sample_rate, rng, 1100, 7500) * envelopes.attack_decay(n, sample_rate, 0.001, 0.045)
    tone = oscillators.triangle(oscillators.sweep(230, 160, n), n, sample_rate) \
        * envelopes.attack_decay(n, sample_rate, 0.001, 0.03)
    return envelopes.fade(0.8 * rattle + 0.55 * tone, sample_rate, fade_out=0.02)


def hat(sample_rate: int, rng: np.random.Generator, decay: float = 0.012) -> np.ndarray:
    n = int(max(0.04, decay * 5) * sample_rate)
    body = noise.band(n, sample_rate, rng, 6500, None) * envelopes.attack_decay(n, sample_rate, 0.0005, decay)
    return envelopes.fade(body, sample_rate, fade_out=0.008)
