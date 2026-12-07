"""The game flow inside the Battle scene: Countdown, Battle, Round End, Match End and Pause.

Three state domains meet here, each with its own owner:

* the **match** (``MatchManager``: rounds, scores, result) and the
  **round** (``RoundLifecycle``: preparing, countdown, playing, ending)
  own the *rules*,
* the **game flow** (these states) owns the *orchestration*: which systems
  run this frame, which UI is shown and which input is accepted,
* every game object owns its own lifecycle (alive, destroyed).

The flow states are not a second copy of the round's state. Where the
game is in the match is read from the match and the round
(``flow_state_for``), and a state switches as soon as that answer changes.
Only Pause is the players' own decision, so it is the only state entered
by input, and it remembers the state it froze.

UI per state is declared, not computed: each state names the HUD sections
it shows (``hud_sections``) and draws its own overlay (countdown, result,
pause menu). One HUD serves every state; nothing is duplicated per state.
"""

import logging
import math
from dataclasses import dataclass
from enum import Enum, auto
from typing import Callable, ClassVar, FrozenSet, Mapping, Optional

import pygame

import strings
from audio.audio_mixer import AudioMixer
from battle.battlefield import Battlefield
from rounds.match_manager import FIRST_ROUND, MatchManager, MatchPhase
from rounds.round_lifecycle import RoundPhase
from scenes.scene_id import SceneId
from settings import UiSettings
from state_machines.countdown import Countdown
from state_machines.game_state_machine import GameState
from ui.center_text import CenterText
from ui.colors import UI_TEXT
from ui.hud import Hud, HudSection, MatchInfo
from ui.menu import MenuCommand
from ui.pause_menu import PauseChoice, PauseMenu
from ui.round_result_banner import RoundResultBanner
from ui.text_cache import TextCache

logger = logging.getLogger(__name__)

BATTLE_FLOW_NAME = "Battle flow"
CONTINUE_HINT_BOTTOM_MARGIN = 40


class BattleStateId(Enum):
    COUNTDOWN = auto()  # tanks wait at their spawn points; nothing moves
    BATTLE = auto()  # the round is being fought
    ROUND_END = auto()  # the round is decided: wrecks burn, then the result is shown
    MATCH_END = auto()  # every round played; the final result stays
    PAUSED = auto()  # everything frozen; the pause menu is open


@dataclass(frozen=True)
class PlayerCommand:
    """A menu command and the player who gave it: states decide who may do what.

    The Pause button arrives as ``MenuCommand.BACK``, the same "menu
    button" meaning it has in every menu: in play it opens the pause menu,
    in the pause menu it goes back to the game.
    """

    player_id: int
    command: MenuCommand


# Every legal switch. MATCH_END has no way out *inside* the battle: after a
# match the players go back to the main menu, which is a scene switch.
# Leaving PAUSED is allowed back to a state that can be paused, or to
# COUNTDOWN for a restarted match.
BATTLE_STATE_TRANSITIONS: Mapping[BattleStateId, FrozenSet[BattleStateId]] = {
    BattleStateId.COUNTDOWN: frozenset({BattleStateId.BATTLE, BattleStateId.PAUSED}),
    BattleStateId.BATTLE: frozenset({BattleStateId.ROUND_END, BattleStateId.PAUSED}),
    BattleStateId.ROUND_END: frozenset({BattleStateId.COUNTDOWN, BattleStateId.MATCH_END, BattleStateId.PAUSED}),
    BattleStateId.MATCH_END: frozenset(),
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


def match_info(match: MatchManager) -> MatchInfo:
    """The match as the HUD shows it. Before round 1 exists (one frame), it is already "round 1"."""
    current_round = match.current_round
    number = current_round.number if current_round is not None else FIRST_ROUND
    return MatchInfo(number, match.total_rounds, tuple(match.scores.values()))


@dataclass(frozen=True)
class BattleContext:
    """What the battle states share. They coordinate these systems; they do not own them.

    ``leave_battle`` and ``quit_game`` are the scene's and the application's
    doors: a state asks to go to another scene or to quit, and the owner
    of that decision (``BattleScene`` / the game loop) carries it out at a
    safe moment. ``release_held_buttons`` stops a button that a menu used
    from also acting in the game (see ``PlayerInput.suppress_held_buttons``).
    """

    battlefield: Battlefield
    match: MatchManager
    audio: AudioMixer
    ui: UiSettings
    hud: Hud
    result_banner: RoundResultBanner
    center_text: CenterText
    hint_text: TextCache
    pause_menu: PauseMenu
    leave_battle: Callable[[SceneId], None]
    quit_game: Callable[[], None]
    release_held_buttons: Callable[[], None]


class FlowState(GameState[BattleStateId]):
    """A state the match leads to by itself (every state but Pause).

    Each frame: advance the world as much as this state allows
    (``advance_world``), let the match advance, then follow the match if
    it has moved on to another flow state. The world goes first, so the
    match judges the round after the frame's physics, and two tanks
    destroyed in the same frame are a draw.

    Drawing is layered the same way in every state: the world, then the
    state's own overlay (countdown, result banner), then the HUD sections
    the state declares, so the HUD is never covered by the dimmed result.
    """

    can_pause: ClassVar[bool] = True
    hud_sections: ClassVar[HudSection] = HudSection.ALL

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

    def handle_command(self, command: object) -> Optional[BattleStateId]:
        if isinstance(command, PlayerCommand) and command.command is MenuCommand.BACK and self.can_pause:
            # The player who pressed Pause owns the menu. If both press in the
            # same frame, the first one (player order) keeps it.
            if not self._context.pause_menu.is_open:
                self._context.pause_menu.open(command.player_id)
            return BattleStateId.PAUSED
        return None

    def render(self, surface: pygame.Surface) -> None:
        context = self._context
        context.battlefield.render(surface)
        self.render_overlay(surface)
        context.hud.render(surface, match_info(context.match), context.battlefield.player_statuses(), self.hud_sections)

    def render_overlay(self, surface: pygame.Surface) -> None:
        """What this state draws over the world, under the HUD; nothing by default."""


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
    """The round is being fought: the whole world runs and the players have the controls.

    For a moment after the countdown, "FIGHT!" is shown. It is read from
    the round's own clock (time spent PLAYING), so there is no extra timer
    to keep in sync, and it freezes with everything else during a pause.
    """

    state_id = BattleStateId.BATTLE

    def render_overlay(self, surface: pygame.Surface) -> None:
        current_round = self._context.match.current_round
        if current_round is not None and current_round.time_in_phase < self._context.ui.hud.fight_message_duration:
            self._context.center_text.render(surface, strings.BATTLE_FIGHT)


class RoundEndState(FlowState):
    """The round is decided. The world keeps running (survivor coasting, wreck burning) without combat.

    Combat was already stopped by the round when it entered ENDING; this
    state does not need to stop anything itself. Once the round is
    FINISHED, its result is shown with the countdown to the next round.
    The HUD keeps the score and who was destroyed; ammunition and bonuses
    no longer matter, so they are hidden.
    """

    state_id = BattleStateId.ROUND_END
    hud_sections = HudSection.MATCH | HudSection.HEALTH

    def render_overlay(self, surface: pygame.Surface) -> None:
        current_round = self._context.match.current_round
        if current_round is not None and current_round.phase is RoundPhase.FINISHED:
            self._context.result_banner.render(surface, self._context.match.time_until_next_round)


class MatchEndState(FlowState):
    """Every round is played. The final result is shown (and logged) and stays; nothing restarts.

    After a short delay (so a shot fired at the very end cannot skip the
    result by accident), Fire or Pause takes the players back to the main
    menu. That is the only way out: no new round ever starts from here.
    """

    state_id = BattleStateId.MATCH_END
    can_pause = False  # nothing is running that pausing would protect
    hud_sections = HudSection.MATCH

    def __init__(self, context: BattleContext) -> None:
        super().__init__(context)
        self._input_delay = Countdown(context.ui.menu.match_end_continue_delay)

    @property
    def accepts_continue(self) -> bool:
        return not self._input_delay.is_running

    def enter(self, previous: Optional[GameState[BattleStateId]]) -> None:
        self._input_delay = Countdown(self._context.ui.menu.match_end_continue_delay)
        result = self._context.match.result
        if result is None:
            return
        self._context.result_banner.show_final(result)
        verdict = strings.LOG_MATCH_DRAW if result.is_draw else strings.LOG_MATCH_WINNER.format(player_id=result.winner)
        logger.info(strings.LOG_MATCH_FINISHED.format(result=verdict, scores=dict(result.scores)))

    def update(self, delta_time: float) -> Optional[BattleStateId]:
        self._input_delay.update(delta_time)
        return super().update(delta_time)

    def handle_command(self, command: object) -> Optional[BattleStateId]:
        is_continue = isinstance(command, PlayerCommand) and command.command in (MenuCommand.CONFIRM, MenuCommand.BACK)
        if is_continue and self.accepts_continue:
            self._context.leave_battle(SceneId.MAIN_MENU)
        return None

    def render_overlay(self, surface: pygame.Surface) -> None:
        self._context.result_banner.render(surface, None)
        if self.accepts_continue:
            hint = self._context.hint_text.get(strings.MATCH_END_CONTINUE, UI_TEXT)
            width, height = surface.get_size()
            surface.blit(hint, hint.get_rect(midbottom=(width // 2, height - CONTINUE_HINT_BOTTOM_MARGIN)))


class PausedState(GameState[BattleStateId]):
    """Everything stops exactly where it is; the pause menu decides what happens next.

    ``update`` does nothing: the world, the match and the round are not
    advanced, so positions, shells, health, ammunition, bonus timers,
    scores and every countdown keep their values. The frozen state is
    still drawn (with its HUD), then the pause menu over it.

    The menu's choices, each delegated to the system that owns it:

    =========  =========================================================
    Resume     back to the state that was paused (the game flow)
    Restart    ``MatchManager.restart``, then the match countdown
    Main Menu  ask the scene to switch; leaving the scene cleans up
    Exit       ask the application to quit (the game loop's shutdown)
    =========  =========================================================

    Pause policy: sound effects freeze with the world and continue on
    resume (``AudioMixer.pause_effects``); the music keeps playing.
    """

    state_id = BattleStateId.PAUSED

    def __init__(self, context: BattleContext) -> None:
        self._context = context
        self._paused: Optional[GameState[BattleStateId]] = None
        self._choices: Mapping[PauseChoice, Callable[[], Optional[BattleStateId]]] = {
            PauseChoice.RESUME: lambda: self.resumes_to,
            PauseChoice.RESTART: self._restart,
            PauseChoice.MAIN_MENU: self._leave_to_main_menu,
            PauseChoice.EXIT: self._exit_game,
        }

    @property
    def resumes_to(self) -> Optional[BattleStateId]:
        return None if self._paused is None else self._paused.state_id  # type: ignore[return-value]

    def enter(self, previous: Optional[GameState[BattleStateId]]) -> None:
        self._paused = previous
        self._context.audio.pause_effects()

    def exit(self) -> None:
        self._context.audio.resume_effects()
        self._context.pause_menu.close()
        # The Fire button that chose Resume is still held on the next frame.
        self._context.release_held_buttons()
        self._paused = None  # no stale reference to the frozen state

    def handle_command(self, command: object) -> Optional[BattleStateId]:
        if not isinstance(command, PlayerCommand):
            return None
        choice = self._context.pause_menu.handle(command.player_id, command.command)
        return self._choices[choice]() if choice is not None else None

    def render(self, surface: pygame.Surface) -> None:
        if self._paused is not None:
            self._paused.render(surface)
        self._context.pause_menu.render(surface)

    def _restart(self) -> BattleStateId:
        self._context.match.restart()
        return flow_state_for(self._context.match)

    def _leave_to_main_menu(self) -> None:
        self._context.leave_battle(SceneId.MAIN_MENU)

    def _exit_game(self) -> None:
        self._context.quit_game()
