import numpy as np

from core.generation_context import GenerationContext
from core.sound_generator import SoundGenerator, standard_parameters
from synthesis import envelopes, noise, spatial
from synthesis.instruments import INSTRUMENTS
from synthesis.phrases import render_phrase


class BonusPickupSound(SoundGenerator):
    """Rising major arpeggio with bell and sparkle."""

    sound_id = "bonus_pickup"
    description = "Positive ascending pickup chime"
    category = "gameplay"
    level_db = -5.0
    PARAMETERS = standard_parameters(0.6, 0.25, 3.0)
    _NOTES = ((0.0, 0.09, 76, 0.8), (0.065, 0.09, 80, 0.85), (0.13, 0.09, 83, 0.9), (0.195, 0.38, 88, 1.0))

    def generate(self, context: GenerationContext) -> np.ndarray:
        n, rate = context.length, context.sample_rate
        pitch, brightness = context.number("pitch"), context.number("intensity")
        stretch = context.number("duration") / 0.6
        rng = context.rng("variation")
        transpose = pitch * 2 ** (int(rng.integers(-1, 2)) / 12)
        chip = render_phrase(self._NOTES, INSTRUMENTS["square_lead"], n, rate, transpose, stretch)
        bell = render_phrase(self._NOTES, INSTRUMENTS["bell"], n, rate, transpose * 2, stretch)
        sparkle = noise.band(n, rate, context.rng("sparkle"), 7000, None) \
            * envelopes.custom([(0, 0), (0.18 * stretch, 0), (0.22 * stretch, 1), (n / rate, 0)], n, rate) ** 2
        mix = 0.45 * chip + 0.55 * bell + 0.06 * brightness * sparkle
        return spatial.echo(mix, rate, 0.09 * stretch, 0.4, 0.22)
