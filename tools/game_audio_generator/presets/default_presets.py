"""Named presets. "default" always means the defaults declared by the sound class."""
from __future__ import annotations

from types import MappingProxyType

from core.exceptions import ParameterError

PRESETS = MappingProxyType({
    "explosion": {
        "small": {"duration": 1.0, "intensity": 0.55, "pitch": 1.4},
        "huge": {"duration": 3.2, "intensity": 1.0, "pitch": 0.7},
    },
    "tank_shooting": {
        "light": {"duration": 0.7, "intensity": 0.55, "pitch": 1.35},
        "heavy": {"duration": 1.4, "intensity": 1.0, "pitch": 0.75},
    },
    "tank_engine": {
        "idle": {"rpm": 20.0, "intensity": 0.55},
        "revving": {"rpm": 38.0, "intensity": 0.95},
    },
    "background_music": {
        "battle": {"bpm": 140, "key": "E", "scale": "minor"},
        "tension": {"bpm": 112, "key": "D", "scale": "phrygian", "lead_instrument": "triangle_lead",
                    "arp_volume": 0.35, "drum_volume": 0.6},
        "march": {"bpm": 120, "key": "C", "scale": "mixolydian", "lead_instrument": "brass"},
        "menu": {"bpm": 96, "key": "A", "scale": "dorian", "drum_volume": 0.25, "lead_volume": 0.55},
    },
})


def preset_names(sound: str) -> list[str]:
    return ["default", *sorted(PRESETS.get(sound, {}))]


def preset_parameters(sound: str, name: str) -> dict:
    if name == "default":
        return {}
    try:
        return dict(PRESETS[sound][name])
    except KeyError:
        raise ParameterError(f"Unknown preset '{name}' for '{sound}'. Available: {preset_names(sound)}") from None
