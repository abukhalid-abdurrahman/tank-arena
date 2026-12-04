import numpy as np

from core.generation_context import GenerationContext
from core.parameters import Parameter
from core.sound_generator import SoundGenerator, standard_parameters
from synthesis import dynamics, envelopes, modulation, noise, oscillators
from synthesis.filters import circular_band
from synthesis.utilities import add_wrapped, unit_peak


class TankMovementSound(SoundGenerator):
    """Steel tracks: metal link clanks, squeaks and ground crunch."""

    sound_id = "tank_movement"
    description = "Clanking metal tracks over ground (loop)"
    category = "tank"
    loopable = True
    level_db = -6.0
    PARAMETERS = (*standard_parameters(3.0, 1.0, 30.0),
                  Parameter("link_rate", 9.0, 3.0, 20.0, help="track link hits per second"))

    def generate(self, context: GenerationContext) -> np.ndarray:
        n, rate = context.length, context.sample_rate
        pitch, power = context.number("pitch"), context.number("intensity")
        rng = context.rng("links")
        count = max(2, 2 * round(context.number("link_rate") * n / rate / 2))
        period = n / count

        clanks = np.zeros(n)
        thuds = np.zeros(n)
        length = context.samples(0.16)
        for i in range(count):
            accent = 1.0 if i % 2 == 0 else 0.6
            start = int(i * period + rng.normal(0, 0.05) * period)
            base = rng.uniform(330, 420) * pitch
            ring = oscillators.modal([base, base * 2.32, base * 3.87, base * 6.1],
                                     [0.035, 0.025, 0.016, 0.009], [1.0, 0.7, 0.5, 0.35], length, rate, rng)
            hit = noise.band(length, rate, rng, 900, 5000) * envelopes.attack_decay(length, rate, 0.0005, 0.006)
            clank = (0.5 * ring + 0.9 * hit) * envelopes.fade(np.ones(length), rate, 0.0005, 0.02)
            add_wrapped(clanks, clank, start, accent * rng.uniform(0.7, 1.0))
            # A second, looser link rattles shortly after.
            add_wrapped(clanks, clank, start + int(period * rng.uniform(0.25, 0.5)), 0.28)
            thud = oscillators.sine(oscillators.sweep(90 * pitch, 45 * pitch, length), length, rate)
            add_wrapped(thuds, thud * envelopes.attack_decay(length, rate, 0.004, 0.03), start, accent)

        crunch = noise.periodic_band(n, rate, context.rng("crunch"), 250, 2200)
        grain = np.abs(noise.slow_random(n, rate, context.rng("grain"), 45.0))
        crunch *= grain ** 2
        rumble = noise.periodic_band(n, rate, context.rng("rumble"), 28, 110, 3)

        squeak_rng = context.rng("squeak")
        squeaks = np.zeros(n)
        size = context.samples(0.22)
        for _ in range(max(1, round(n / rate))):
            frequency = squeak_rng.uniform(1700, 2600) * pitch
            tone = oscillators.sine(modulation.vibrato(frequency, size, rate, 31, 0.025), size, rate)
            add_wrapped(squeaks, tone * np.hanning(size), int(squeak_rng.integers(n)))

        mix = (0.8 * unit_peak(clanks) + 0.55 * unit_peak(thuds) + 0.42 * rumble
               + 0.35 * unit_peak(crunch) + 0.035 * unit_peak(squeaks))
        mix = dynamics.saturate(unit_peak(mix), 0.8 + 1.8 * power)
        return circular_band(mix, rate, high=8000)
