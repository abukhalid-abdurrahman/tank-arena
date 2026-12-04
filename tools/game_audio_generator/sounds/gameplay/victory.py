import numpy as np

from core.generation_context import GenerationContext
from core.sound_generator import SoundGenerator, standard_parameters
from synthesis import spatial
from synthesis.instruments import INSTRUMENTS, kick, snare
from synthesis.phrases import render_phrase
from synthesis.utilities import add_at, unit_peak


class VictorySound(SoundGenerator):
    """Major-key fanfare that ends on a held tonic chord."""

    sound_id = "victory"
    description = "Short triumphant fanfare"
    category = "gameplay"
    level_db = -3.0
    PARAMETERS = standard_parameters(2.8, 1.5, 8.0)
    _MELODY = ((0.00, 0.13, 72, .8), (0.14, 0.13, 72, .8), (0.28, 0.13, 72, .85), (0.42, 0.36, 76, 1),
               (0.80, 0.22, 74, .85), (1.04, 0.22, 77, .9), (1.30, 1.30, 79, 1))
    _HARMONY = ((0.42, 0.36, 72, 1), (0.80, 0.22, 71, 1), (1.04, 0.22, 74, 1),
                (1.30, 1.30, 72, 1), (1.30, 1.30, 76, 1))
    _BASS = ((0.00, 0.40, 48, 1), (0.42, 0.36, 48, 1), (0.80, 0.46, 43, 1), (1.30, 1.30, 48, 1))

    def generate(self, context: GenerationContext) -> np.ndarray:
        n, rate = context.length, context.sample_rate
        pitch, power = context.number("pitch"), context.number("intensity")
        stretch = context.number("duration") / 2.8
        parts = (("pulse_lead", self._MELODY, 0.6), ("brass", self._HARMONY, 0.28),
                 ("synth_bass", self._BASS, 0.4))
        mix = sum(level * render_phrase(notes, INSTRUMENTS[name], n, rate, pitch, stretch)
                  for name, notes, level in parts)
        drums = np.zeros(n)
        rng = context.rng("drums")
        for time in (0.0, 0.14, 0.28, 1.04):
            add_at(drums, snare(rate, rng), context.samples(time * stretch), 0.6)
        for time in (0.42, 1.30):
            add_at(drums, kick(rate), context.samples(time * stretch), 1.0)
            add_at(drums, unit_peak(snare(rate, rng)), context.samples(time * stretch), 0.35)
        mix = mix + (0.15 + 0.25 * power) * drums
        return spatial.reverb(mix, rate, 0.7, 0.22, context.rng("room"), 5000)
