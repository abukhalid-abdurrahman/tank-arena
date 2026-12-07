"""Battle scene (Scene ID 1).

Current state: a full match is played automatically. Each round resets
the arena (tanks at their spawn points, crates restored) and counts down
(longer before the first round), then both players drive and shoot until
one tank (or both, in the same frame) is destroyed. The result is shown,
the winner scores, and the next round follows. After the configured
number of rounds the final result is shown and nothing restarts. Either
player can pause and resume at any time before the match is over.
"""

import random
from typing import Optional, Tuple

import pygame

import strings
from arena.level_definition import LevelDefinition
from audio.audio_mixer import AudioMixer
from battle.battlefield import Battlefield
from input_system.actions import InputAction, InputEvent, InputEventType
from input_system.input_system import InputSystem
from resources.asset_catalog import MusicId
from resources.resource_manager import ResourceManager
from rounds.match_manager import MatchManager
from rounds.round_referee import RoundOutcome
from scenes.battle_states import (
    BATTLE_FLOW_NAME,
    BATTLE_STATE_TRANSITIONS,
    BattleCommand,
    BattleContext,
    BattlePlayState,
    BattleStateId,
    CountdownState,
    MatchEndState,
    PausedState,
    RoundEndState,
    flow_state_for,
)
from scenes.scene import Scene
from scenes.scene_id import SceneId
from settings import BattleSettings
from state_machines.game_state_machine import GameStateMachine
from ui.center_text import CenterText
from ui.round_result_banner import RoundResultBanner


class BattleScene(Scene):
    """Wires the match, the world and the game flow together; holds no rules of its own.

    State management is hierarchical. The ``SceneManager`` owns the
    application flow (Loading -> Battle, later Main Menu), and this scene
    is one of its states. Inside it, a ``GameStateMachine`` owns the
    battle's flow (Countdown, Battle, Round End, Match End, Pause; see
    ``scenes.battle_states``). That is why there is no second scene
    manager and no ``if paused`` anywhere in gameplay code: the active
    flow state decides which systems run this frame.

    Collaborators, each with one job:

    * ``Battlefield``: the world (arena, tanks, shells, bonuses, physics,
      effects) and how to reset it between rounds,
    * ``MatchManager``: the rules (rounds, countdowns, scores, result). It
      drives the Battlefield through the small ``RoundStage`` interface,
    * the flow states: orchestration, drawing on top, accepting pause,
    * ``RoundResultBanner`` and ``CenterText``: minimal presentation.

    The scene builds them, forwards a destroyed tank from the world to the
    match, turns the players' PAUSE action into a command, and cleans up.
    """

    music = MusicId.BACKGROUND

    def __init__(
        self,
        resources: ResourceManager,
        settings: BattleSettings,
        input_system: InputSystem,
        screen_size: Tuple[int, int],
        audio: AudioMixer,
        level: LevelDefinition,
        rng: Optional[random.Random] = None,
    ) -> None:
        self._resources = resources
        self._settings = settings
        self._input_system = input_system
        self._screen_size = screen_size
        self._audio = audio
        self._level = level
        self._rng = rng
        # Built in on_enter, which is where a scene fetches its assets.
        self._battlefield: Optional[Battlefield] = None
        self._match: Optional[MatchManager] = None
        self._flow: Optional[GameStateMachine[BattleStateId]] = None
        self._result_banner: Optional[RoundResultBanner] = None

    @property
    def battlefield(self) -> Battlefield:
        if self._battlefield is None:
            raise RuntimeError(strings.SCENE_NOT_ENTERED.format(part="battlefield"))
        return self._battlefield

    @property
    def match(self) -> MatchManager:
        if self._match is None:
            raise RuntimeError(strings.SCENE_NOT_ENTERED.format(part="match"))
        return self._match

    @property
    def flow(self) -> GameStateMachine[BattleStateId]:
        if self._flow is None:
            raise RuntimeError(strings.SCENE_NOT_ENTERED.format(part="game flow"))
        return self._flow

    @property
    def state(self) -> BattleStateId:
        """The battle's current game state (Countdown, Battle, Round End, Match End or Paused)."""
        return self.flow.current_id

    def on_enter(self) -> None:
        settings = self._settings
        self._result_banner = RoundResultBanner(self._resources, self._screen_size, settings.rounds.result_duration)
        self._battlefield = Battlefield(
            self._resources,
            settings,
            self._input_system,
            self._audio,
            self._level,
            on_player_eliminated=self._on_player_eliminated,
            rng=self._rng,
        )
        self._match = MatchManager(
            (player.player_id for player in settings.players),
            settings.match,
            settings.rounds,
            stage=self._battlefield,
            on_round_finished=self._announce_result,
        )
        # The arena is ready (built and its spawn points checked): the match may begin.
        self._match.start()
        context = BattleContext(
            self._battlefield, self._match, self._audio, self._result_banner, CenterText(self._resources, self._screen_size)
        )
        self._flow = GameStateMachine(
            BATTLE_FLOW_NAME,
            (
                CountdownState(context),
                BattlePlayState(context),
                RoundEndState(context),
                MatchEndState(context),
                PausedState(context),
            ),
            BATTLE_STATE_TRANSITIONS,
            initial=flow_state_for(self._match),
        )
        for player in settings.players:
            self._input_system.player(player.player_id).subscribe(self._on_player_input)

    def on_exit(self) -> None:
        # Unsubscribe first, so no input can reach a scene that is being torn down.
        for player in self._settings.players:
            self._input_system.player(player.player_id).unsubscribe(self._on_player_input)
        if self._flow is not None:
            self._flow.shutdown()  # e.g. leaving while paused resumes the sound effects
        if self._battlefield is not None:
            self._battlefield.destroy_all()

    def update(self, delta_time: float) -> Optional[SceneId]:
        self.flow.update(delta_time)
        return None

    def render(self, surface: pygame.Surface) -> None:
        self.flow.render(surface)

    def _on_player_input(self, event: InputEvent) -> None:
        # Arrives during InputSystem.update, before this frame's scene update;
        # the flow applies the resulting switch at the start of that update.
        if event.action is InputAction.PAUSE and event.event_type is InputEventType.PRESSED:
            self.flow.handle_command(BattleCommand.TOGGLE_PAUSE)

    def _on_player_eliminated(self, player_id: int) -> None:
        if self._match is not None:
            self._match.eliminate(player_id)

    def _announce_result(self, outcome: RoundOutcome) -> None:
        if self._result_banner is not None:
            self._result_banner.show(outcome)
        rounds = self._settings.rounds
        self._audio.play(rounds.draw_sound if outcome.is_draw else rounds.victory_sound)
