import numpy as np

from core.generation_context import GenerationContext
from core.sound_generator import SoundGenerator, standard_parameters
from synthesis import dynamics, envelopes, noise, oscillators
from synthesis.utilities import add_at, unit_peak


class ProjectileImpactSound(SoundGenerator):
    """Bright armour hit with ricochet whine and small debris."""

    sound_id = "projectile_impact"
    description = "Sharp metallic projectile hit with debris"
    category = "combat"
    level_db = -3.0
    PARAMETERS = standard_parameters(0.55, 0.15, 3.0)

    def generate(self, context: GenerationContext) -> np.ndarray:
        n, rate = context.length, context.sample_rate
        pitch, power = context.number("pitch"), context.number("intensity")
        rng = context.rng("metal")

        snap = noise.band(n, rate, context.rng("snap"), 2000, 12000) \
            * envelopes.attack_decay(n, rate, 0.0003, 0.008)
        base = rng.uniform(850, 1100) * pitch
        ring = oscillators.modal([base, base * 1.58, base * 2.43, base * 3.9],
                                 [0.07, 0.05, 0.035, 0.02], [1, 0.8, 0.55, 0.3], n, rate, rng)
        punch = oscillators.sine(oscillators.sweep(260 * pitch, 70 * pitch, n, 8), n, rate) \
            * envelopes.attack_decay(n, rate, 0.001, 0.035)
        burst = noise.band(n, rate, context.rng("burst"), 300, 3000) \
            * envelopes.attack_decay(n, rate, 0.001, 0.045)
        whine = oscillators.sine(oscillators.sweep(3800 * pitch, 1500 * pitch, n, 2), n, rate) \
            * envelopes.attack_decay(n, rate, 0.012, 0.075)

        debris = np.zeros(n)
        pieces = context.rng("debris")
        size = context.samples(0.025)
        for _ in range(int(6 + 18 * power)):
            time = 0.03 + pieces.exponential(0.09)
            low = pieces.uniform(1200, 5000)
            tick = noise.band(size, rate, pieces, low, low * 1.8) \
                * envelopes.attack_decay(size, rate, 0.0004, pieces.uniform(0.002, 0.006))
            add_at(debris, tick, context.samples(time), pieces.uniform(0.3, 1.0) * np.exp(-time / 0.2))

        mix = (0.8 * snap + 0.4 * unit_peak(ring) + 0.75 * punch + 0.65 * burst
               + 0.09 * whine + 0.45 * debris)
        return dynamics.saturate(unit_peak(mix), 1.0 + 2.0 * power)
