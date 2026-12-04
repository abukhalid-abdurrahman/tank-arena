import numpy as np

from core.generation_context import GenerationContext
from core.sound_generator import SoundGenerator, standard_parameters
from synthesis import envelopes, filters, noise, oscillators, spatial
from synthesis.instruments import INSTRUMENTS
from synthesis.phrases import render_phrase


class DefeatSound(SoundGenerator):
    """Slow chromatic descent in a minor key over a sinking drone."""

    sound_id = "defeat"
    description = "Dark descending defeat phrase"
    category = "gameplay"
    level_db = -4.0
    PARAMETERS = standard_parameters(3.4, 1.8, 10.0)
    _MELODY = ((0.00, 0.42, 67, .9), (0.45, 0.42, 63, .85), (0.90, 0.42, 62, .8),
               (1.35, 0.30, 60, .8), (1.70, 1.55, 55, 1))
    _CHORDS = ((0.00, 0.88, 51, 1), (0.90, 0.80, 50, 1), (1.70, 1.60, 48, 1), (1.70, 1.60, 51, .8))
    _BASS = ((0.00, 0.88, 36, 1), (0.90, 0.80, 31, 1), (1.70, 1.60, 24, 1))

    def generate(self, context: GenerationContext) -> np.ndarray:
        n, rate = context.length, context.sample_rate
        pitch, power = context.number("pitch"), context.number("intensity")
        stretch = context.number("duration") / 3.4
        parts = (("triangle_lead", self._MELODY, 0.6), ("pad", self._CHORDS, 0.3),
                 ("synth_bass", self._BASS, 0.38))
        mix = sum(level * render_phrase(notes, INSTRUMENTS[name], n, rate, pitch, stretch)
                  for name, notes, level in parts)
        sink = oscillators.sine(oscillators.sweep(70 * pitch, 30 * pitch, n), n, rate)
        wind = noise.band(n, rate, context.rng("wind"), 90, 500)
        shape = envelopes.custom([(0, 0), (1.7 * stretch, 0.4), (1.9 * stretch, 1), (n / rate, 0)], n, rate)
        mix = mix + shape * (0.25 * sink + 0.12 * power * wind)
        mix = spatial.reverb(mix, rate, 1.0, 0.3, context.rng("room"), 2500)
        mix = filters.low_pass(mix, rate, 4200)
        return envelopes.fade(mix, rate, fade_out=0.35 * stretch)
