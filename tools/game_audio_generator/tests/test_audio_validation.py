import numpy as np
import pytest

from audio_engine.audio_buffer import AudioBuffer
from audio_engine.validation import validate
from core.exceptions import AudioValidationError
from synthesis import dynamics, envelopes, filters, noise, oscillators


@pytest.mark.parametrize("samples", [np.array([]), np.array([0.0, np.nan]), np.array([np.inf]),
                                     np.array([1.2]), np.zeros(100)])
def test_bad_audio_is_rejected(samples):
    with pytest.raises(AudioValidationError):
        validate(AudioBuffer(samples, 44_100))


def test_wrong_shape_is_rejected():
    with pytest.raises(AudioValidationError):
        AudioBuffer(np.zeros((10, 3)), 44_100)


def test_normalize_handles_silence_and_empty():
    assert not dynamics.normalize(np.zeros(10), -1).any()
    assert dynamics.normalize(np.zeros(0), -1).size == 0


def test_fade_starts_and_ends_at_zero():
    faded = envelopes.fade(np.ones((1000, 2)), 1000, 0.1, 0.1)
    assert not faded[0].any() and not faded[-1].any()


def test_envelope_rejects_decreasing_times():
    with pytest.raises(ValueError):
        envelopes.custom([(0, 0), (0.5, 1), (0.2, 0)], 100, 100)


def test_filters_attenuate_the_stop_band():
    tone = oscillators.sine(5000, 44_100, 44_100)
    assert np.abs(filters.low_pass(tone, 44_100, 200)[1000:]).max() < 0.01
    assert np.abs(filters.circular_band(tone, 44_100, high=200)).max() < 0.01


def test_pink_noise_has_more_low_than_high_energy():
    spectrum = np.abs(np.fft.rfft(noise.pink(44_100, np.random.default_rng(1)))) ** 2
    assert spectrum[20:200].mean() > 10 * spectrum[5000:15000].mean()
