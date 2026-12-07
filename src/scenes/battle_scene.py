"""Battle scene (Scene ID 1).

A full match: each round resets the arena (tanks at their spawn points,
crates restored) and counts down (longer before the first round), then
both players drive and shoot until one tank (or both, in the same frame)
is destroyed. The result is shown, the winner scores, and the next round
follows. A HUD shows health, ammunition, bonuses, round and score
throughout. After the last round the final result stays until a player
continues to the main menu. Either player can open the pause menu
(Resume, Restart, Main Menu, Exit) at any time before the match is over.
"""

import random
from typing import Callable, Optional, Tuple

import pygame

import strings
from arena.level_definition import LevelDefinition
from audio.audio_mixer import AudioMixer
from battle.battlefield import Battlefield
from input_system.actions import InputEvent
from input_system.input_system import InputSystem
from resources.asset_catalog import FontId, MusicId
from resources.resource_manager import ResourceManager
from rounds.match_manager import MatchManager
from rounds.round_referee import RoundOutcome
from scenes.battle_states import (
    BATTLE_FLOW_NAME,
    BATTLE_STATE_TRANSITIONS,
    BattleContext,
    BattlePlayState,
    BattleStateId,
    CountdownState,
    MatchEndState,
    PausedState,
    PlayerCommand,
    RoundEndState,
    flow_state_for,
)
from scenes.scene import Scene
from scenes.scene_id import SceneId
from settings import BattleSettings, UiSettings
from state_machines.game_state_machine import GameStateMachine
from ui.center_text import CenterText
from ui.hud import Hud
from ui.menu_input import MenuInputTranslator
from ui.pause_menu import PauseMenu
from ui.round_result_banner import RoundResultBanner
from ui.text_cache import TextCache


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
    * the flow states: orchestration, which UI is shown, which input counts,
    * the UI (``Hud``, ``PauseMenu``, ``RoundResultBanner``, ``CenterText``):
      presentation only; it reads the systems above and returns choices.

    The scene builds them, forwards a destroyed tank from the world to the
    match, turns the players' input events into menu commands for the
    flow, and cleans up. It also owns the scene's one way out: a state may
    ask to leave (``leave_battle``) and the scene answers from ``update``,
    the moment the SceneManager expects a switch.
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
        ui_settings: UiSettings,
        quit_game: Callable[[], None],
        rng: Optional[random.Random] = None,
    ) -> None:
        self._resources = resources
        self._settings = settings
        self._ui_settings = ui_settings
        self._quit_game = quit_game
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
        self._context: Optional[BattleContext] = None
        self._menu_input = MenuInputTranslator()
        self._next_scene: Optional[SceneId] = None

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
    def context(self) -> BattleContext:
        """What the flow states share, UI included (the HUD, the pause menu)."""
        if self._context is None:
            raise RuntimeError(strings.SCENE_NOT_ENTERED.format(part="battle context"))
        return self._context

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
        ui = self._ui_settings
        self._context = context = BattleContext(
            battlefield=self._battlefield,
            match=self._match,
            audio=self._audio,
            ui=ui,
            hud=Hud(self._resources, self._screen_size, ui.hud),
            result_banner=self._result_banner,
            center_text=CenterText(self._resources, self._screen_size),
            hint_text=TextCache(self._resources.get_font(FontId.PRESS_START_2P, ui.menu.hint_font_size)),
            pause_menu=PauseMenu(self._resources, self._screen_size, ui.menu, self._audio.play),
            leave_battle=self._leave,
            quit_game=self._quit_game,
            release_held_buttons=self._release_held_buttons,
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
        # The Fire press that chose "Start Game" must not count as a shot.
        self._release_held_buttons()

    def on_exit(self) -> None:
        # Unsubscribe first, so no input can reach a scene that is being torn down.
        for player in self._settings.players:
            self._input_system.player(player.player_id).unsubscribe(self._on_player_input)
        if self._flow is not None:
            self._flow.shutdown()  # e.g. leaving while paused resumes the sound effects
        if self._battlefield is not None:
            self._battlefield.destroy_all()

    def update(self, delta_time: float) -> Optional[SceneId]:
        if self._next_scene is not None:
            return self._next_scene  # leave before anything else moves
        self.flow.update(delta_time)
        return None

    def render(self, surface: pygame.Surface) -> None:
        self.flow.render(surface)

    def _on_player_input(self, event: InputEvent) -> None:
        # Arrives during InputSystem.update, before this frame's scene update;
        # the flow applies a resulting switch at the start of that update.
        # Every event becomes a menu command, and the active state decides
        # whether it means anything: in Battle only Pause does, in the pause
        # menu only its owner's commands do. Driving and shooting never come
        # through here; tanks read their own PlayerInput.
        command = self._menu_input.translate(event)
        if command is not None:
            self.flow.handle_command(PlayerCommand(event.player_id, command))

    def _leave(self, scene_id: SceneId) -> None:
        if self._next_scene is None:
            self._next_scene = scene_id

    def _release_held_buttons(self) -> None:
        for player in self._settings.players:
            self._input_system.player(player.player_id).suppress_held_buttons()

    def _on_player_eliminated(self, player_id: int) -> None:
        if self._match is not None:
            self._match.eliminate(player_id)

    def _announce_result(self, outcome: RoundOutcome) -> None:
        if self._result_banner is not None:
            self._result_banner.show(outcome)
        rounds = self._settings.rounds
        self._audio.play(rounds.draw_sound if outcome.is_draw else rounds.victory_sound)
