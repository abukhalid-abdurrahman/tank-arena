"""A headless Battle scene with fake assets, input and mixer, plus helpers to play it frame by frame."""

import random

from arena_fixtures import OPEN_LEVEL
from audio_fakes import make_mixer
from combat_fakes import FakeResources
from game_objects.projectile import Projectile
from input_fakes import FakeInputSystem
from input_system.actions import InputAction
from scenes.battle_scene import BattleScene
from settings import BattleSettings, MatchSettings, RoundSettings, UiSettings

SCREEN_SIZE = (1280, 720)
FRAME = 1 / 60

# No countdowns at all, so a test reaches the fight within a few frames.
# Short endings and results keep multi-round tests fast.
INSTANT_START = MatchSettings(start_countdown=0.0)
QUICK_ROUNDS = RoundSettings(countdown_duration=0.0, ending_duration=0.5, result_duration=1.0)


def quick_battle_settings(**overrides) -> BattleSettings:
    return BattleSettings(**{"match": INSTANT_START, "rounds": QUICK_ROUNDS, **overrides})


class Battle:
    """A BattleScene and its fakes. By default it is entered and played until the first round's fight starts."""

    def __init__(self, settings=None, level=OPEN_LEVEL, seed=4, enter=True, fight=True, ui=None):
        self.settings = settings or quick_battle_settings()
        self.input = FakeInputSystem()
        self.mixer, self.backend = make_mixer()
        self.resources = FakeResources()
        self.quit_requests = 0
        self.scene = BattleScene(
            self.resources,
            self.settings,
            self.input,
            SCREEN_SIZE,
            self.mixer,
            level,
            ui or UiSettings(),
            quit_game=self._record_quit,
            rng=random.Random(seed),
        )
        if enter:
            self.scene.on_enter()
            if fight:
                self.run_until_fighting()

    @property
    def battlefield(self):
        return self.scene.battlefield

    @property
    def match(self):
        return self.scene.match

    @property
    def round(self):
        return self.match.current_round

    def tank(self, player_id):
        return next(tank for tank in self.battlefield.tanks if tank.player_id == player_id)

    def live(self, kind):
        return [item for item in self.battlefield.game_objects if isinstance(item, kind) and not item.is_destroyed]

    def projectiles(self):
        return self.live(Projectile)

    def update(self):
        self.scene.update(FRAME)

    def run(self, seconds):
        for _ in range(round(seconds / FRAME)):
            self.update()

    def run_until(self, condition, limit_seconds=20.0):
        for _ in range(round(limit_seconds / FRAME)):
            if condition():
                return
            self.update()
        raise AssertionError("condition not reached in time")

    def run_until_fighting(self):
        self.run_until(lambda: self.match.is_combat_active)

    def press(self, player_id, **axes):
        """Hold actions, e.g. ``press(1, MOVE=1.0)``; they stay held until changed."""
        self.input.player(player_id).apply({InputAction[name]: value for name, value in axes.items()})

    @property
    def state(self):
        return self.scene.state

    def toggle_pause(self, player_id=1):
        """Tap the player's PAUSE action; the switch happens at the start of the next update."""
        self.tap(player_id, "PAUSE")

    def tap(self, player_id, action):
        """Press and release a button action, e.g. ``tap(1, "SHOOT")`` to confirm in a menu."""
        self.press(player_id, **{action: 1.0})
        self.press(player_id, **{action: 0.0})

    def navigate(self, player_id, direction):
        """Push and release the MOVE axis: +1 is Up, -1 is Down in a menu."""
        self.press(player_id, MOVE=float(direction))
        self.press(player_id, MOVE=0.0)

    def _record_quit(self):
        self.quit_requests += 1

    def fire(self, *player_ids):
        """Tap Shoot for one frame: at most one shell per player."""
        for player_id in player_ids:
            self.press(player_id, SHOOT=1.0)
        self.update()
        for player_id in player_ids:
            self.press(player_id, SHOOT=0.0)

    def sounds_played(self, sound_id):
        return sum(1 for channel in self.backend.channels if channel.sound is sound_id)
