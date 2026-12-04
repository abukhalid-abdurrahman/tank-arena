import numpy as np

from core.generation_context import GenerationContext
from core.sound_generator import SoundGenerator, standard_parameters
from synthesis import envelopes, noise, oscillators, spatial
from synthesis.instruments import INSTRUMENTS
from synthesis.phrases import render_phrase


class ButtonSelectionSound(SoundGenerator):
    """Two-note confirmation with a mechanical switch click."""

    sound_id = "button_selection"
    description = "Clear two-tone confirmation"
    category = "ui"
    level_db = -8.0
    PARAMETERS = standard_parameters(0.2, 0.1, 1.0)
    _NOTES = ((0.0, 0.055, 76, 0.8), (0.05, 0.14, 83, 1.0))

    def generate(self, context: GenerationContext) -> np.ndarray:
        n, rate = context.length, context.sample_rate
        pitch = context.number("pitch") * context.rng("detune").uniform(0.995, 1.005)
        stretch = context.number("duration") / 0.2
        tone = render_phrase(self._NOTES, INSTRUMENTS["square_lead"], n, rate, pitch, stretch)
        shine = render_phrase(self._NOTES, INSTRUMENTS["bell"], n, rate, pitch, stretch)
        click = noise.band(n, rate, context.rng("click"), 1500, 6000) \
            * envelopes.exponential_decay(n, rate, 0.003)
        thump = oscillators.sine(oscillators.sweep(220, 90, n), n, rate) \
            * envelopes.attack_decay(n, rate, 0.001, 0.018)
        mix = 0.5 * tone + 0.4 * shine + context.number("intensity") * (0.35 * click + 0.3 * thump)
        return spatial.echo(mix, rate, 0.045, 0.3, 0.15)
