import numpy as np
import pytest

from audio_engine.audio_config import AudioConfig
from audio_engine.engine import AudioEngine
from audio_engine.mixer import Layer
from core.exceptions import ConfigurationError, RegistrationError, UnknownSoundError
from core.sound_generator import SoundGenerator, standard_parameters
from core.sound_registry import SoundRegistry
from effects import Delay, Reverb
from main import main
from synthesis import oscillators


class Beep(SoundGenerator):
    sound_id = "beep"
    description = "test"
    category = "test"
    PARAMETERS = standard_parameters(0.2)

    def generate(self, context):
        return oscillators.sine(440, context.length, context.sample_rate)


def test_new_sound_needs_no_engine_change(tmp_path):
    engine = AudioEngine(registry=SoundRegistry())
    engine.register(Beep())
    assert engine.generate("beep", tmp_path / "beep.wav", seed=1).path.exists()
    with pytest.raises(RegistrationError):
        engine.register(Beep())


def test_unknown_sound(engine):
    with pytest.raises(UnknownSoundError):
        engine.render("nope")


def test_random_seed_is_reported_and_reusable(engine):
    first = engine.render("explosion")
    second = engine.render("explosion", seed=first.seed)
    np.testing.assert_array_equal(first.buffer.samples, second.buffer.samples)


@pytest.mark.parametrize("channels", [1, 2])
def test_forced_channels_rate_and_volume(channels):
    engine = AudioEngine(AudioConfig(sample_rate=22_050, channels=channels, volume=0.5))
    buffer = engine.render("button_selection", seed=1).buffer
    assert (buffer.channels, buffer.sample_rate) == (channels, 22_050)
    assert buffer.peak <= 0.5


def test_zero_volume_gives_valid_silence():
    assert AudioEngine(AudioConfig(volume=0.0)).render("menu_navigation", seed=1).buffer.peak == 0


def test_invalid_configuration():
    with pytest.raises(ConfigurationError):
        AudioConfig(sample_rate=10)


def test_master_effects_are_applied(engine):
    wet = AudioEngine(registry=engine.registry, master_effects=[Delay(0.05), Reverb()])
    for name in ("button_selection", "tank_engine"):
        assert not np.array_equal(wet.render(name, seed=1).buffer.samples,
                                  engine.render(name, seed=1).buffer.samples)


def test_mix_layers(engine, tmp_path):
    shot = engine.render("tank_shooting", seed=1).buffer
    mixed = engine.mix([Layer(shot), Layer(shot, offset=0.5, pan=0.5)], tmp_path / "mix.wav")
    assert mixed.channels == 2
    assert mixed.frames == shot.frames + 22_050
    assert mixed.peak <= 1.0


def test_cli(tmp_path, capsys):
    target = tmp_path / "explosion.wav"
    assert main(["list"]) == 0
    assert main(["generate", "explosion", "--output", str(target), "--seed", "42",
                 "--param", "pitch=0.7"]) == 0
    assert main(["verify", str(tmp_path)]) == 0
    assert main(["generate", "nope"]) == 2
    assert "tank_engine" in capsys.readouterr().out
