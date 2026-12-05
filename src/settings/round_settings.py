"""Round lifecycle timing and the sounds that announce a result.

Units: time in seconds.
"""

from dataclasses import dataclass

from resources.asset_catalog import SoundId
from settings.schema import bounded


@dataclass(frozen=True)
class RoundSettings:
    """How a finished round winds down and when the next one starts."""

    # From the decisive hit until the result appears: the wreck's explosion
    # and smoke play out and the survivor rolls to a stop.
    ending_duration: float = bounded(1.5, minimum=0.0)
    # How long the result stays on screen before the next round starts.
    result_duration: float = bounded(3.0, minimum=0.0)
    victory_sound: SoundId = SoundId.VICTORY
    # Nobody won, so a draw is announced with the "defeat" jingle.
    draw_sound: SoundId = SoundId.DEFEAT
