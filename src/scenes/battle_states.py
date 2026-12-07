"""The game flow inside the Battle scene: Countdown, Battle, Round End, Match End and Pause.

Three state domains meet here, each with its own owner:

* the **match** (``MatchManager``: rounds, scores, result) and the
  **round** (``RoundLifecycle``: preparing, countdown, playing, ending)
  own the *rules*,
* the **game flow** (these states) owns the *orchestration*: which systems
  run this frame, what is drawn on top and which input is accepted,
* every game object owns its own lifecycle (alive, destroyed).

The flow states are not a second copy of the round's state. Where the
game is in the match is read from the match and the round
(``flow_state_for``), and a state switches as soon as that answer changes.
Only Pause is the players' own decision, so it is the only state entered
by input, and it remembers the state it froze.
"""

import logging
import math
from dataclasses import dataclass
from enum import Enum, auto
from typing import FrozenSet, Mapping, Optional

import pygame

import strings
from audio.audio_mixer import AudioMixer
from battle.battlefield import Battlefield
from rounds.match_manager import MatchManager, MatchPhase
from rounds.round_lifecycle import RoundPhase
from state_machines.game_state_machine import GameState
from ui.center_text import CenterText
from ui.round_result_banner import RoundResultBanner

logger = logging.getLogger(__name__)

BATTLE_FLOW_NAME = "Battle flow"


class BattleStateId(Enum):
    COUNTDOWN = auto()  # tanks wait at their spawn points; nothing moves
    BATTLE = auto()  # the round is being fought
    ROUND_END = auto()  # the round is decided: wrecks burn, then the result is shown
    MATCH_END = auto()  # every round played; the final result stays
    PAUSED = auto()  # everything frozen until resumed


class BattleCommand(Enum):
    TOGGLE_PAUSE = auto()


# Every legal switch. MATCH_END -> COUNTDOWN exists only for an explicit
# ``MatchManager.rematch()``; the match never restarts by itself, so in
# normal play MATCH_END is the end of the road. Leaving PAUSED is only
# allowed back to a state that can be paused.
BATTLE_STATE_TRANSITIONS: Mapping[BattleStateId, FrozenSet[BattleStateId]] = {
    BattleStateId.COUNTDOWN: frozenset({BattleStateId.BATTLE, BattleStateId.PAUSED}),
    BattleStateId.BATTLE: frozenset({BattleStateId.ROUND_END, BattleStateId.PAUSED}),
    BattleStateId.ROUND_END: frozenset({BattleStateId.COUNTDOWN, BattleStateId.MATCH_END, BattleStateId.PAUSED}),
    BattleStateId.MATCH_END: frozenset({BattleStateId.COUNTDOWN}),
    BattleStateId.PAUSED: frozenset({BattleStateId.COUNTDOWN, BattleStateId.BATTLE, BattleStateId.ROUND_END}),
}

# Which flow state each phase of the current round belongs to.
ROUND_PHASE_STATES: Mapping[RoundPhase, BattleStateId] = {
    RoundPhase.PREPARING: BattleStateId.COUNTDOWN,
    RoundPhase.COUNTDOWN: BattleStateId.COUNTDOWN,
    RoundPhase.PLAYING: BattleStateId.BATTLE,
    RoundPhase.ENDING: BattleStateId.ROUND_END,
    RoundPhase.FINISHED: BattleStateId.ROUND_END,
}


def flow_state_for(match: MatchManager) -> BattleStateId:
    """Where the game flow should be, read from the match and its current round (never from Pause)."""
    if match.phase is MatchPhase.FINISHED:
        return BattleStateId.MATCH_END
    current_round = match.current_round
    if current_round is None:
        return BattleStateId.COUNTDOWN  # the match has started; its first round is created next frame
    return ROUND_PHASE_STATES[current_round.phase]


@dataclass(frozen=True)
class BattleContext:
    """What the battle states share. They coordinate these systems; they do not own them."""

    battlefield: Battlefield
    match: MatchManager
    audio: AudioMixer
    result_banner: RoundResultBanner
    center_text: CenterText


class FlowState(GameState[BattleStateId]):
    """A state the match leads to by itself (every state but Pause).

    Each frame: advance the world as much as this state allows
    (``advance_world``), let the match advance, then follow the match if
    it has moved on to another flow state. The world goes first, so the
    match judges the round after the frame's physics, and two tanks
    destroyed in the same frame are a draw.
    """

    can_pause: bool = True

    def __init__(self, context: BattleContext) -> None:
        self._context = context

    def advance_world(self, delta_time: float) -> None:
        """Which parts of the world run in this state."""
        self._context.battlefield.simulate(delta_time)

    def update(self, delta_time: float) -> Optional[BattleStateId]:
        self.advance_world(delta_time)
        self._context.match.update(delta_time)
        target = flow_state_for(self._context.match)
        return None if target is self.state_id else target

    def handle_command(self, command: Enum) -> Optional[BattleStateId]:
        if command is BattleCommand.TOGGLE_PAUSE and self.can_pause:
            return BattleStateId.PAUSED
        return None

    def render(self, surface: pygame.Surface) -> None:
        self._context.battlefield.render(surface)
        self.render_overlay(surface)

    def render_overlay(self, surface: pygame.Surface) -> None:
        """What this state draws over the world; nothing by default."""


class CountdownState(FlowState):
    """Before a round: the battlefield is reset and the tanks wait, locked, at their spawn points.

    Only animations run (``Battlefield.animate``): no fixed steps, so no
    movement, no shells in flight and no collisions, while leftover smoke
    keeps drifting. The countdown itself is the round's (the first round
    of a match counts down longer); this state only shows it.
    """

    state_id = BattleStateId.COUNTDOWN

    def advance_world(self, delta_time: float) -> None:
        self._context.battlefield.animate(delta_time)

    def render_overlay(self, surface: pygame.Surface) -> None:
        current_round = self._context.match.current_round
        if current_round is None or current_round.phase is not RoundPhase.COUNTDOWN:
            return
        seconds_left = math.ceil(current_round.time_left_in_phase)
        if seconds_left > 0:
            self._context.center_text.render(surface, str(seconds_left))


class BattlePlayState(FlowState):
    """The round is being fought: the whole world runs and the players have the controls."""

    state_id = BattleStateId.BATTLE


class RoundEndState(FlowState):
    """The round is decided. The world keeps running (survivor coasting, wreck burning) without combat.

    Combat was already stopped by the round when it entered ENDING; this
    state does not need to stop anything itself. Once the round is
    FINISHED, its result is shown with the countdown to the next round.
    """

    state_id = BattleStateId.ROUND_END

    def render_overlay(self, surface: pygame.Surface) -> None:
        current_round = self._context.match.current_round
        if current_round is not None and current_round.phase is RoundPhase.FINISHED:
            self._context.result_banner.render(surface, self._context.match.time_until_next_round)


class MatchEndState(FlowState):
    """Every round is played. The final result is shown (and logged) and stays; nothing restarts."""

    state_id = BattleStateId.MATCH_END
    can_pause = False  # nothing is running that pausing would protect

    def enter(self, previous: Optional[GameState[BattleStateId]]) -> None:
        result = self._context.match.result
        if result is None:
            return
        self._context.result_banner.show_final(result)
        verdict = strings.LOG_MATCH_DRAW if result.is_draw else strings.LOG_MATCH_WINNER.format(player_id=result.winner)
        logger.info(strings.LOG_MATCH_FINISHED.format(result=verdict, scores=dict(result.scores)))

    def render_overlay(self, surface: pygame.Surface) -> None:
        self._context.result_banner.render(surface, None)


class PausedState(GameState[BattleStateId]):
    """Everything stops exactly where it is, and resumes into the state that was paused.

    ``update`` does nothing: the world, the match and the round are not
    advanced, so positions, shells, scores and every countdown keep their
    values. The frozen state is still drawn, with the pause label on top.

    Pause policy: sound effects freeze with the world and continue on
    resume (``AudioMixer.pause_effects``); the music keeps playing.
    """

    state_id = BattleStateId.PAUSED

    def __init__(self, context: BattleContext) -> None:
        self._context = context
        self._paused: Optional[GameState[BattleStateId]] = None

    @property
    def resumes_to(self) -> Optional[BattleStateId]:
        return None if self._paused is None else self._paused.state_id  # type: ignore[return-value]

    def enter(self, previous: Optional[GameState[BattleStateId]]) -> None:
        self._paused = previous
        self._context.audio.pause_effects()

    def exit(self) -> None:
        self._context.audio.resume_effects()
        self._paused = None  # no stale reference to the frozen state

    def handle_command(self, command: Enum) -> Optional[BattleStateId]:
        return self.resumes_to if command is BattleCommand.TOGGLE_PAUSE else None

    def render(self, surface: pygame.Surface) -> None:
        if self._paused is not None:
            self._paused.render(surface)
        self._context.center_text.render(surface, strings.BATTLE_PAUSED)
