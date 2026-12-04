import numpy as np

from core.generation_context import GenerationContext
from core.parameters import Parameter
from core.sound_generator import SoundGenerator, standard_parameters
from synthesis import dynamics, envelopes, modulation, noise, oscillators
from synthesis.filters import circular_band
from synthesis.utilities import add_wrapped, loop_frequency, unit_peak


class TankEngineSound(SoundGenerator):
    """Small diesel engine: individual cylinder firings plus a harmonic drone."""

    sound_id = "tank_engine"
    description = "Deep diesel tank engine rumble (loop)"
    category = "tank"
    loopable = True
    level_db = -7.0
    PARAMETERS = (*standard_parameters(4.0, 1.0, 30.0),
                  Parameter("rpm", 26.0, 12.0, 60.0, help="firing rate in Hz"))

    def generate(self, context: GenerationContext) -> np.ndarray:
        n, rate = context.length, context.sample_rate
        pitch, drive = context.number("pitch"), context.number("intensity")
        firing = loop_frequency(context.number("rpm") * pitch, n, rate)
        wobble = noise.slow_random(n, rate, context.rng("wobble"), 3.0)

        # Combustion pulses with small timing and strength differences per cylinder.
        rng = context.rng("firing")
        count = max(1, round(firing * n / rate))
        period = n / count
        cylinders = rng.uniform(0.7, 1.0, 6)
        pulses = np.zeros(n)
        length = context.samples(0.09)
        for i in range(count):
            thump = oscillators.sine(oscillators.sweep(95 * pitch, 48 * pitch, length), length, rate)
            thump *= envelopes.attack_decay(length, rate, 0.003, 0.022)
            crack = noise.band(length, rate, rng, 120, 900) * envelopes.attack_decay(length, rate, 0.001, 0.008)
            start = int(i * period + rng.normal(0, 0.025) * period)
            strength = cylinders[i % 6] * rng.uniform(0.9, 1.1)
            add_wrapped(pulses, thump + (0.35 + 0.35 * drive) * crack, start, strength)

        # Drone locked to the firing rate. Pitch wobble has zero mean, so the loop closes.
        base = modulation.pitch_modulate(firing * 2, wobble - wobble.mean(), 0.25)
        base *= firing * 2 / base.mean()
        drone = (0.7 * oscillators.sine(base, n, rate)
                 + 0.35 * oscillators.sawtooth(base * 1.5, n, rate, 0.25)
                 + 0.2 * oscillators.square(base * 2, n, rate, 0.1, 0.3))
        drone = circular_band(drone, rate, high=650 * pitch, order=3)

        # Intake hiss and valve rattle, pulsing at the firing rate.
        gate = oscillators.sine(firing, n, rate)
        rattle = noise.periodic_band(n, rate, context.rng("rattle"), 1400, 3800)
        rattle = modulation.amplitude_modulate(rattle, gate, 0.95)
        rumble = noise.periodic_band(n, rate, context.rng("rumble"), 30, 140)

        # Exhaust bark: mid-band noise opened by each firing, audible on small speakers.
        bark = noise.periodic_band(n, rate, context.rng("bark"), 180, 900)
        bark *= unit_peak(np.abs(circular_band(pulses, rate, high=60)))
        mix = (0.8 * unit_peak(pulses) + 0.55 * unit_peak(drone) + 0.18 * rumble
               + 0.55 * unit_peak(bark) + 0.14 * drive * rattle)
        mix = modulation.amplitude_modulate(mix, noise.slow_random(n, rate, context.rng("level"), 2.0), 0.18)
        mix = dynamics.saturate(unit_peak(mix), 1.0 + 2.0 * drive)
        return circular_band(mix, rate, high=5000)
