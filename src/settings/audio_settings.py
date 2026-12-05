"""Audio configuration: volumes, mute, mixer channels and music transitions."""

from dataclasses import dataclass

from settings.schema import bounded

# pygame's default of 8 channels is too few: two tanks keep 4 engine/track
# loops running all the time, leaving 4 for shots, impacts and explosions.
MIN_CHANNELS = 8
MAX_CHANNELS = 64


@dataclass(frozen=True)
class AudioSettings:
    """Global audio levels. Per-sound levels (e.g. engine idle volume) are multiplied by these."""

    effects_volume: float = bounded(0.8, minimum=0.0, maximum=1.0)
    music_volume: float = bounded(0.35, minimum=0.0, maximum=1.0)
    # Start the game muted (e.g. during a workshop). Volumes are kept, so unmuting restores them.
    muted: bool = False
    # Key that toggles mute at any time. A key name as pygame spells it.
    mute_key: str = "m"
    channels: int = bounded(16, minimum=MIN_CHANNELS, maximum=MAX_CHANNELS)
    # Seconds to fade music in when a track starts and out when it stops.
    music_fade_duration: float = bounded(1.0, minimum=0.0)
