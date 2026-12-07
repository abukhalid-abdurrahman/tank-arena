"""Battle scene (Scene ID 1).

Current state: a full match is played automatically. After a short
start delay, each round resets the arena (tanks at their spawn points,
crates restored), counts down, and lets both players drive and shoot
until one tank (or both, in the same frame) is destroyed. The result is
shown, the winner scores a point, and the next round follows. After the
configured number of rounds the match is over and stays over.
"""

import random
from typing import Optional, Tuple

import pygame

import strings
from arena.level_definition import LevelDefinition
from audio.audio_mixer import AudioMixer
from battle.battlefield import Battlefield
from input_system.input_system import InputSystem
from resources.asset_catalog import MusicId
from resources.resource_manager import ResourceManager
from rounds.match_manager import MatchManager
from rounds.round_lifecycle import RoundPhase
from rounds.round_referee import RoundOutcome
from scenes.scene import Scene
from scenes.scene_id import SceneId
from settings import BattleSettings
from ui.round_result_banner import RoundResultBanner


class BattleScene(Scene):
    """Wires the match to the world it is played in, then updates and draws both.

    Three collaborators, each with one job:

    * ``Battlefield``: the world (arena, tanks, shells, bonuses, physics,
      effects) and how to reset it between rounds,
    * ``MatchManager``: the rules (rounds, countdowns, scores, result). It
      drives the Battlefield through the small ``RoundStage`` interface,
    * ``RoundResultBanner``: presentation of a finished round.

    The scene owns none of the rules. It builds the three, forwards a
    destroyed tank from the world to the match, and keeps the frame order:

    1. ``Battlefield.update``: fixed physics steps, then the frame update.
       Every hit and destruction of this frame has happened afterwards.
    2. ``MatchManager.update``: the round is judged once, after all of the
       frame's physics, so two tanks destroyed in the same frame are a draw.
    3. ``render``: the world, then the result banner while a round's result
       is shown.

    One scene instance is one match. Between rounds only round-specific
    things are reset (see ``Battlefield``); walls and rocks are built once.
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

    def on_exit(self) -> None:
        if self._battlefield is not None:
            self._battlefield.destroy_all()

    def update(self, delta_time: float) -> Optional[SceneId]:
        self.battlefield.update(delta_time)
        self.match.update(delta_time)
        return None

    def render(self, surface: pygame.Surface) -> None:
        self.battlefield.render(surface)
        current_round = self.match.current_round
        if current_round is not None and current_round.phase is RoundPhase.FINISHED and self._result_banner is not None:
            self._result_banner.render(surface, self.match.time_until_next_round)

    def _on_player_eliminated(self, player_id: int) -> None:
        if self._match is not None:
            self._match.eliminate(player_id)

    def _announce_result(self, outcome: RoundOutcome) -> None:
        if self._result_banner is not None:
            self._result_banner.show(outcome)
        rounds = self._settings.rounds
        self._audio.play(rounds.draw_sound if outcome.is_draw else rounds.victory_sound)
