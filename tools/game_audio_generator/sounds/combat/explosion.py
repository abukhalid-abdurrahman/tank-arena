import numpy as np

from core.generation_context import GenerationContext
from core.sound_generator import SoundGenerator, standard_parameters
from synthesis import dynamics, envelopes, filters, modulation, noise, oscillators, spatial
from synthesis.utilities import add_at, unit_peak


class ExplosionSound(SoundGenerator):
    """Transient, sub bass, darkening noise body, secondary blasts and debris."""

    sound_id = "explosion"
    description = "Deep explosion with debris and long decay"
    category = "combat"
    level_db = -0.8
    PARAMETERS = standard_parameters(2.2, 0.5, 8.0)

    def generate(self, context: GenerationContext) -> np.ndarray:
        n, rate = context.length, context.sample_rate
        pitch, power = context.number("pitch"), context.number("intensity")
        seconds = n / rate

        transient = noise.band(n, rate, context.rng("transient"), 800, 9000) \
            * envelopes.attack_decay(n, rate, 0.0005, 0.02)
        sub = oscillators.sine(oscillators.sweep(105 * pitch, 27 * pitch, n, 4), n, rate) \
            * envelopes.attack_decay(n, rate, 0.008, seconds * 0.2)
        body = filters.closing_low_pass(noise.white(n, context.rng("body")), rate,
                                        5200 * pitch, 420 * pitch, seconds * 0.16)
        flutter = noise.slow_random(n, rate, context.rng("flutter"), 18)
        body = modulation.amplitude_modulate(unit_peak(body), flutter, 0.55) \
            * envelopes.attack_decay(n, rate, 0.006, seconds * 0.22)
        rumble = unit_peak(filters.low_pass(noise.pink(n, context.rng("rumble")), rate, 130, 3)) \
            * envelopes.attack_decay(n, rate, 0.07, seconds * 0.3)

        secondary = np.zeros(n)
        rng = context.rng("secondary")
        for _ in range(int(2 + 3 * power)):
            size = context.samples(0.3)
            hit = noise.band(size, rate, rng, 60, rng.uniform(700, 1800)) \
                * envelopes.attack_decay(size, rate, 0.003, 0.05)
            hit += oscillators.sine(oscillators.sweep(90, 40, size), size, rate) \
                * envelopes.attack_decay(size, rate, 0.003, 0.07)
            start = rng.uniform(0.09, 0.5) * seconds
            add_at(secondary, unit_peak(hit), context.samples(start), rng.uniform(0.25, 0.55))

        debris = np.zeros(n)
        pieces = context.rng("debris")
        for _ in range(int((25 + 60 * power) * min(seconds, 3.0) / 2)):
            time = 0.06 + pieces.beta(1.4, 3.0) * seconds * 0.85
            size = context.samples(0.03)
            low = pieces.uniform(500, 4500)
            tick = noise.band(size, rate, pieces, low, low * 1.7) \
                * envelopes.attack_decay(size, rate, 0.0005, pieces.uniform(0.002, 0.008))
            add_at(debris, tick, context.samples(time), pieces.uniform(0.15, 0.8) * (1 - time / seconds))

        mix = 0.75 * transient + 0.75 * sub + 1.25 * body + 0.35 * rumble + 0.65 * secondary + 0.4 * debris
        mix = dynamics.saturate(unit_peak(mix), 1.5 + 3.0 * power)
        mix = spatial.reverb(mix, rate, 1.1, 0.25, context.rng("room"), 2500)
        mix = dynamics.compress(mix, rate, -14, 2.5, 0.003, 0.18)
        return envelopes.fade(mix, rate, fade_out=0.3 * seconds)
