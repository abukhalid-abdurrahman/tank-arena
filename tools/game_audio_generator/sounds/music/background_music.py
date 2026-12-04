import numpy as np

from core.generation_context import GenerationContext
from core.parameters import Parameter
from core.sound_generator import SoundGenerator
from effects import Compressor, apply_chain_periodic
from sounds.music.composer import STEPS_PER_BAR, Composer
from synthesis.dynamics import saturate
from synthesis.instruments import INSTRUMENTS, hat, kick, snare
from synthesis.theory import KEYS, SCALES, degree_to_midi, midi_to_frequency
from synthesis.utilities import add_wrapped, pan, unit_peak

LEADS = ("pulse_lead", "square_lead", "triangle_lead", "brass", "bell")
BASSES = ("synth_bass", "triangle_bass")
ARPS = ("chip_arp", "bell", "square_lead")


def _volume(name: str, default: float) -> Parameter:
    return Parameter(name, default, 0.0, 1.0, help="layer volume")


class BackgroundMusic(SoundGenerator):
    """Looping 16-bit style battle theme with lead, bass, arpeggio, pad and drums.

    The loop always holds a whole number of bars. To keep the exact requested
    duration, the tempo is adjusted slightly when necessary.
    """

    sound_id = "background_music"
    description = "Procedural 16-bit battle theme (loop, stereo)"
    category = "music"
    loopable = True
    level_db = -5.0
    PARAMETERS = (
        Parameter("duration", 54.857142857142854, 4.0, 600.0, help="seconds (default = 32 bars at 140 BPM)"),
        Parameter("bpm", 140.0, 60.0, 220.0, help="target tempo"),
        Parameter("key", "E", choices=KEYS),
        Parameter("scale", "minor", choices=tuple(SCALES)),
        Parameter("lead_instrument", "pulse_lead", choices=LEADS),
        Parameter("bass_instrument", "synth_bass", choices=BASSES),
        Parameter("arp_instrument", "chip_arp", choices=ARPS),
        _volume("lead_volume", 0.75), _volume("bass_volume", 0.8), _volume("arp_volume", 0.45),
        _volume("pad_volume", 0.35), _volume("drum_volume", 0.8),
    )

    @staticmethod
    def bar_count(duration: float, bpm: float) -> int:
        return max(1, round(duration * bpm / 240.0))

    def generate(self, context: GenerationContext) -> np.ndarray:
        n, rate = context.length, context.sample_rate
        bars = self.bar_count(context.number("duration"), context.number("bpm"))
        step_samples = n / (bars * STEPS_PER_BAR)
        key, scale = context.text("key"), context.text("scale")
        composer = Composer(context.rng("composition"))
        drum_rng = context.rng("drums")
        kit = {"kick": kick(rate), "snare": snare(rate, drum_rng), "hat": hat(rate, drum_rng)}
        voices = {
            "lead": (INSTRUMENTS[context.text("lead_instrument")], 5 if KEYS.index(key) < KEYS.index("F") else 4, 0.92),
            "bass": (INSTRUMENTS[context.text("bass_instrument")], 2, 0.85),
            "arp": (INSTRUMENTS[context.text("arp_instrument")], 4, 0.9),
            "pad": (INSTRUMENTS["pad"], 3, 1.0),
        }
        parts = {name: np.zeros(n) for name in (*voices, *kit)}
        cache: dict[tuple[str, int, int], np.ndarray] = {}
        for bar in range(bars):
            for event in composer.bar(bar, bars):
                start = int(round((bar * STEPS_PER_BAR + event.step) * step_samples))
                if event.part in kit:
                    add_wrapped(parts[event.part], kit[event.part], start, event.velocity)
                    continue
                instrument, octave, gate = voices[event.part]
                note = degree_to_midi(event.degree, key, scale, octave)
                cached = (event.part, note, event.length)
                if cached not in cache:
                    seconds = event.length * step_samples / rate * gate
                    cache[cached] = instrument.play(midi_to_frequency(note), seconds, rate)
                # Tails that pass the end wrap to the start, which makes the loop seamless.
                add_wrapped(parts[event.part], cache[cached], start, event.velocity)

        step = int(round(step_samples))
        lead = parts["lead"] + 0.28 * np.roll(parts["lead"], 3 * step) + 0.12 * np.roll(parts["lead"], 6 * step)
        drums = 1.0 * parts["kick"] + 0.55 * parts["snare"] + 0.2 * parts["hat"]
        volume = context.number
        mix = (
            pan(volume("lead_volume") * 0.42 * unit_peak(lead), 0.08)
            + pan(volume("bass_volume") * 0.5 * unit_peak(parts["bass"]), 0.0)
            + pan(volume("arp_volume") * 0.28 * unit_peak(parts["arp"]), -0.45)
            + pan(volume("arp_volume") * 0.12 * unit_peak(np.roll(parts["arp"], 2 * step)), 0.55)
            + pan(volume("pad_volume") * 0.24 * unit_peak(parts["pad"]), 0.25)
            + pan(volume("drum_volume") * 0.55 * unit_peak(drums), 0.0)
        )
        mix = apply_chain_periodic(mix, rate, [Compressor(-16, 2.2, 0.008, 0.12)])
        return saturate(unit_peak(mix), 1.2)
