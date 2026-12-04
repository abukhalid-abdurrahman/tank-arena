import numpy as np

from core.generation_context import GenerationContext
from core.parameters import Parameter
from core.sound_generator import SoundGenerator, standard_parameters
from synthesis import dynamics, envelopes, noise, oscillators, spatial
from synthesis.utilities import add_at, unit_peak


class WallCollisionSound(SoundGenerator):
    """Dull heavy hit against masonry with optional hull resonance."""

    sound_id = "wall_collision"
    description = "Heavy collision with a solid wall"
    category = "combat"
    level_db = -3.0
    PARAMETERS = (*standard_parameters(0.6, 0.2, 3.0),
                  Parameter("resonance", 0.5, 0.0, 1.0, help="amount of metallic ringing"))

    def generate(self, context: GenerationContext) -> np.ndarray:
        n, rate = context.length, context.sample_rate
        pitch, power = context.number("pitch"), context.number("intensity")
        rng = context.rng("hull")

        thud = oscillators.sine(oscillators.sweep(115 * pitch, 42 * pitch, n, 5), n, rate) \
            * envelopes.attack_decay(n, rate, 0.003, 0.09)
        stone = noise.band(n, rate, context.rng("stone"), 90, 750 * pitch) \
            * envelopes.attack_decay(n, rate, 0.002, 0.055)
        contact = noise.band(n, rate, context.rng("contact"), 700, 3200) \
            * envelopes.attack_decay(n, rate, 0.001, 0.012)
        hull = oscillators.modal([f * pitch for f in (173, 291, 447, 713)],
                                 [0.16, 0.12, 0.08, 0.05], [1, 0.75, 0.5, 0.3], n, rate, rng)

        rubble = np.zeros(n)
        pieces = context.rng("rubble")
        size = context.samples(0.05)
        for _ in range(int(4 + 10 * power)):
            chip = noise.band(size, rate, pieces, 250, pieces.uniform(900, 2200)) \
                * envelopes.attack_decay(size, rate, 0.001, 0.009)
            add_at(rubble, chip, context.samples(pieces.uniform(0.04, 0.3)), pieces.uniform(0.2, 0.8))

        mix = 0.7 * thud + 1.1 * stone + 0.65 * contact + 0.55 * rubble \
            + 0.45 * context.number("resonance") * unit_peak(hull)
        mix = dynamics.saturate(unit_peak(mix), 1.0 + 2.0 * power)
        return spatial.reverb(mix, rate, 0.25, 0.14, context.rng("room"), 1800)
