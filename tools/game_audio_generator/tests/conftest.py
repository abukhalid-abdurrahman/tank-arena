import pytest

from audio_engine.engine import AudioEngine
from core.sound_registry import SoundRegistry

_REGISTRY = SoundRegistry()
_REGISTRY.discover("sounds")
SOUND_IDS = _REGISTRY.ids()
LOOP_IDS = [g.sound_id for g in _REGISTRY if g.loopable]
# Keeps the music fast in tests: 4 bars instead of 32.
SHORT = {"background_music": {"duration": 4 * 240 / 140}}


@pytest.fixture(scope="session")
def engine() -> AudioEngine:
    return AudioEngine()


@pytest.fixture(scope="session")
def rendered(engine):
    """Every registered sound, rendered once with seed 42."""
    return {name: engine.render(name, SHORT.get(name), seed=42).buffer for name in SOUND_IDS}
