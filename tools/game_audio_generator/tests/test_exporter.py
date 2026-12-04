import os
import wave

import numpy as np
import pytest

from audio_engine.audio_buffer import AudioBuffer
from audio_engine.exporter import WavExporter, read_wav
from conftest import SOUND_IDS
from core.exceptions import ExportError


@pytest.mark.parametrize("name", SOUND_IDS)
def test_wav_metadata_and_content(rendered, tmp_path, name):
    buffer = rendered[name]
    path = WavExporter().export(buffer, tmp_path / f"{name}.wav")
    with wave.open(str(path)) as wav:
        assert wav.getsampwidth() == 2
        assert wav.getframerate() == 44_100
        assert wav.getnchannels() == buffer.channels
        assert wav.getnframes() == buffer.frames
    np.testing.assert_allclose(read_wav(path).samples, buffer.samples, atol=1 / 32767)


@pytest.mark.parametrize("depth", [8, 16])
def test_stereo_channel_order(tmp_path, depth):
    samples = np.tile([0.5, -0.25], (100, 1))
    path = WavExporter(depth).export(AudioBuffer(samples, 8000), tmp_path / "s.wav")
    np.testing.assert_allclose(read_wav(path).samples, samples, atol=1 / 100)


def test_wrong_extension_and_depth(tmp_path):
    with pytest.raises(ExportError):
        WavExporter().export(AudioBuffer(np.zeros(10), 8000), tmp_path / "a.mp3")
    with pytest.raises(ExportError):
        WavExporter(24)


def test_missing_file(tmp_path):
    with pytest.raises(ExportError):
        read_wav(tmp_path / "missing.wav")


@pytest.mark.parametrize("name", SOUND_IDS)
def test_pygame_loads_file(rendered, tmp_path, name):
    os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
    pygame = pytest.importorskip("pygame")
    path = WavExporter().export(rendered[name], tmp_path / f"{name}.wav")
    pygame.mixer.init(44_100, -16, 2, 512)
    try:
        assert pygame.mixer.Sound(str(path)).get_length() == pytest.approx(rendered[name].duration, abs=0.01)
    finally:
        pygame.mixer.quit()
