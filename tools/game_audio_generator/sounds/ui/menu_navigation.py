import numpy as np

from core.generation_context import GenerationContext
from core.sound_generator import SoundGenerator, standard_parameters
from synthesis import envelopes, filters, noise, oscillators


class MenuNavigationSound(SoundGenerator):
    """Soft, very short blip."""

    sound_id = "menu_navigation"
    description = "Subtle cursor movement blip"
    category = "ui"
    level_db = -14.0
    PARAMETERS = standard_parameters(0.06, 0.03, 0.5)

    def generate(self, context: GenerationContext) -> np.ndarray:
        n, rate = context.length, context.sample_rate
        pitch = context.number("pitch") * context.rng("detune").uniform(0.99, 1.01)
        glide = oscillators.sweep(920 * pitch, 1120 * pitch, n)
        tone = oscillators.triangle(glide, n, rate) + 0.2 * oscillators.square(glide * 2, n, rate, duty=0.25)
        click = noise.band(n, rate, context.rng("click"), 3000, 8000) \
            * envelopes.exponential_decay(n, rate, 0.0015)
        mix = tone * envelopes.attack_decay(n, rate, 0.003, 0.016) + 0.2 * context.number("intensity") * click
        return filters.low_pass(mix, rate, 6000)
