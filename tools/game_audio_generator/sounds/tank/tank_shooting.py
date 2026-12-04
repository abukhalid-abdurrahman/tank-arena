import numpy as np

from core.generation_context import GenerationContext
from core.sound_generator import SoundGenerator, standard_parameters
from synthesis import dynamics, envelopes, filters, noise, oscillators, spatial
from synthesis.utilities import add_at, unit_peak


class TankShootingSound(SoundGenerator):
    """Cannon shot: crack, sub boom, pressure wave, breech mechanics and tail."""

    sound_id = "tank_shooting"
    description = "Powerful tank cannon shot"
    category = "tank"
    level_db = -0.8
    PARAMETERS = standard_parameters(1.1, 0.3, 5.0)

    def generate(self, context: GenerationContext) -> np.ndarray:
        n, rate = context.length, context.sample_rate
        pitch, power = context.number("pitch"), context.number("intensity")

        crack = noise.band(n, rate, context.rng("crack"), 1200, 11000) \
            * envelopes.attack_decay(n, rate, 0.0004, 0.011)
        boom = oscillators.sine(oscillators.sweep(160 * pitch, 34 * pitch, n, 6.0), n, rate)
        boom *= envelopes.attack_decay(n, rate, 0.002, 0.17)
        blast = filters.closing_low_pass(noise.white(n, context.rng("blast")), rate, 3500 * pitch, 220, 0.07)
        blast = unit_peak(blast) * envelopes.attack_decay(n, rate, 0.004, 0.13)
        seconds = n / rate
        # The pressure shape is designed for 0.6 s or more; shorter shots compress it.
        squeeze = min(1.0, seconds / 0.6)
        pressure_shape = [(0, 0), (0.025 * squeeze, 1), (0.12 * squeeze, 0.55),
                          (0.45 * squeeze, 0.15), (seconds, 0)]
        pressure = noise.band(n, rate, context.rng("pressure"), 35, 190) \
            * envelopes.custom(pressure_shape, n, rate)

        mechanics = np.zeros(n)
        rng = context.rng("breech")
        size = context.samples(0.12)
        for time, base, level in ((0.012, 620, 0.5), (0.21, 430, 1.0), (0.29, 780, 0.7)):
            ring = oscillators.modal([base * pitch, base * 2.71 * pitch, base * 4.3 * pitch],
                                     [0.025, 0.018, 0.01], [1, 0.7, 0.4], size, rate, rng)
            click = noise.band(size, rate, rng, 1500, 6000) * envelopes.exponential_decay(size, rate, 0.005)
            add_at(mechanics, unit_peak(ring + 1.5 * click), context.samples(time), level)

        body = 0.55 * crack + 1.0 * boom + 0.85 * blast + 0.6 * pressure
        body = dynamics.saturate(unit_peak(body), 1.5 + 3.0 * power)
        mix = body + 0.17 * mechanics
        mix = spatial.reverb(mix, rate, 0.8, 0.22, context.rng("room"), 2200)
        mix = dynamics.compress(mix, rate, -12, 2.5, 0.002, 0.12)
        return envelopes.fade(mix, rate, fade_out=0.25 * seconds)
