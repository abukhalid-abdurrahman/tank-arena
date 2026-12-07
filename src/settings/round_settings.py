"""Match rules, round timing and the sounds that announce a round's result.

Units: time in seconds.
"""

from dataclasses import dataclass

from resources.asset_catalog import SoundId
from settings.schema import bounded

# A match always has at least one round.
MIN_ROUNDS = 1


@dataclass(frozen=True)
class MatchSettings:
    """How long a match is and how it begins.

    Every round is always played, so the match length is a plain round
    count; there is no "first to N wins" rule and no early end.
    """

    total_rounds: int = bounded(5, minimum=MIN_ROUNDS)
    # From the moment the arena is ready until the first round starts its
    # countdown. It is meant to be a little longer than the countdown, so
    # the very first round gives players a longer breath (checked in
    # ``BattleSettings``).
    start_delay: float = bounded(5.0, minimum=0.0)


@dataclass(frozen=True)
class RoundSettings:
    """The timing of one round, and when the next one starts."""

    # After the round is prepared (tanks at their spawn points) and before
    # anyone can drive or shoot.
    countdown_duration: float = bounded(3.0, minimum=0.0)
    # From the decisive hit until the result appears: the wreck's explosion
    # and smoke play out and the survivor rolls to a stop.
    ending_duration: float = bounded(1.5, minimum=0.0)
    # The round transition delay: how long the result stays on screen
    # before the next round is prepared.
    result_duration: float = bounded(3.0, minimum=0.0)
    victory_sound: SoundId = SoundId.VICTORY
    # Nobody won, so a draw is announced with the "defeat" jingle.
    draw_sound: SoundId = SoundId.DEFEAT
