import numpy as np

from core.generation_context import GenerationContext
from core.sound_generator import SoundGenerator, standard_parameters
from synthesis import dynamics, envelopes, filters, modulation, noise, oscillators
from synthesis.utilities import unit_peak


class PlayerDamageSound(SoundGenerator):
    """Distorted falling buzz with a two-pulse alarm shape, unlike the bright projectile hit."""

    sound_id = "player_damage"
    description = "Harsh distorted hit: the player took damage"
    category = "combat"
    level_db = -2.5
    PARAMETERS = standard_parameters(0.45, 0.2, 2.0)

    def generate(self, context: GenerationContext) -> np.ndarray:
        n, rate = context.length, context.sample_rate
        pitch, power = context.number("pitch"), context.number("intensity")
        s = n / rate
        pulses = envelopes.custom([(0, 0), (0.004, 1), (0.27 * s, 0.45), (0.34 * s, 0.08),
                                   (0.37 * s, 0.9), (0.7 * s, 0.35), (s, 0)], n, rate)
        fall = oscillators.sweep(330 * pitch, 85 * pitch, n, 1.5)
        buzz = oscillators.square(fall, n, rate, duty=0.35) + 0.8 * oscillators.sawtooth(fall * 1.062, n, rate)
        growl = modulation.fm(fall * 0.5, 1.41, 3.0 + 4.0 * power, n, rate)
        ringmod = modulation.amplitude_modulate(buzz, oscillators.square(47, n, rate), 0.7)
        impact = noise.band(n, rate, context.rng("impact"), 200, 4000) \
            * envelopes.attack_decay(n, rate, 0.001, 0.04)
        mix = (0.55 * unit_peak(ringmod) + 0.5 * growl) * pulses + 0.8 * impact
        mix = dynamics.saturate(unit_peak(mix), 2.5 + 5.0 * power)
        mix = np.round(mix * 24) / 24  # mild bit reduction for a retro, broken feel
        return filters.low_pass(mix, rate, 5200, 3)
