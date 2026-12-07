"""Match rules, round timing and the sounds that announce a round's result.

Units: time in seconds.
"""

from dataclasses import dataclass

from resources.asset_catalog import SoundId
from settings.schema import bounded

# A match always has at least one round, and a round win is worth something.
MIN_ROUNDS = 1
MIN_POINTS_PER_ROUND_WIN = 1


@dataclass(frozen=True)
class MatchSettings:
    """How long a match is, how it begins and what a round win is worth.

    Every round is always played, so the match length is a plain round
    count; there is no "first to N wins" rule and no early end.
    """

    total_rounds: int = bounded(5, minimum=MIN_ROUNDS)
    # The countdown before the first round (instead of the round countdown).
    # Meant to be longer, so players get a longer breath at the very start
    # (checked in ``BattleSettings``).
    start_countdown: float = bounded(5.0, minimum=0.0)
    points_per_round_win: int = bounded(1, minimum=MIN_POINTS_PER_ROUND_WIN)


@dataclass(frozen=True)
class RoundSettings:
    """The timing of one round, and when the next one starts."""

    # Before every round after the first: tanks wait at their spawn points
    # and nobody can drive or shoot.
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
