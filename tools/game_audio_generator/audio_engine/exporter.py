"""PCM WAV export and import with the standard ``wave`` module."""
from __future__ import annotations

import os
import tempfile
import wave
from pathlib import Path

import numpy as np

from audio_engine.audio_buffer import AudioBuffer
from audio_engine.validation import validate
from core.exceptions import ExportError


class WavExporter:
    def __init__(self, bit_depth: int = 16) -> None:
        if bit_depth not in (8, 16):
            raise ExportError(f"Unsupported bit depth {bit_depth}")
        self.bit_depth = bit_depth

    def to_pcm(self, samples: np.ndarray) -> bytes:
        clipped = np.clip(samples, -1.0, 1.0)
        if self.bit_depth == 16:
            return np.round(clipped * 32767).astype("<i2").tobytes()
        return np.round(clipped * 127 + 128).astype(np.uint8).tobytes()  # 8-bit WAV is unsigned

    def export(self, buffer: AudioBuffer, path: str | os.PathLike[str]) -> Path:
        """Write atomically: a failed export never leaves a half-written file."""
        validate(buffer, allow_silence=True)
        target = Path(path)
        if target.suffix.lower() != ".wav":
            raise ExportError(f"Output path must end with .wav: {target}")
        temporary: str | None = None
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            handle, temporary = tempfile.mkstemp(suffix=".tmp", dir=target.parent)
            with os.fdopen(handle, "wb") as stream, wave.open(stream, "wb") as wav:
                wav.setnchannels(buffer.channels)
                wav.setsampwidth(self.bit_depth // 8)
                wav.setframerate(buffer.sample_rate)
                wav.writeframes(self.to_pcm(buffer.samples))
            os.chmod(temporary, 0o644)
            os.replace(temporary, target)
        except OSError as error:
            raise ExportError(f"Cannot write {target}: {error}") from error
        finally:
            if temporary and os.path.exists(temporary):
                os.remove(temporary)
        return target


def read_wav(path: str | os.PathLike[str]) -> AudioBuffer:
    """Read an 8 or 16-bit PCM WAV file back into float samples."""
    try:
        with wave.open(str(path), "rb") as wav:
            width, channels, rate = wav.getsampwidth(), wav.getnchannels(), wav.getframerate()
            raw = wav.readframes(wav.getnframes())
    except (OSError, wave.Error, EOFError) as error:
        raise ExportError(f"Cannot read {path}: {error}") from error
    if width == 2:
        data = np.frombuffer(raw, "<i2") / 32767
    elif width == 1:
        data = (np.frombuffer(raw, np.uint8) - 128.0) / 127
    else:
        raise ExportError(f"Unsupported sample width {width}")
    return AudioBuffer(data.reshape(-1, channels), rate)
