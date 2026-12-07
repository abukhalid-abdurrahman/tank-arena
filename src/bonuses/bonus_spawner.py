"""Decides when and where bonuses appear."""

import random
from typing import Callable, List, Optional, Tuple

from pygame.math import Vector2

from bonuses.bonus_type import BonusType
from game_objects.game_object import GameObject
from math_utils import TIME_EPSILON
from physics.shapes import RectangleShape
from settings import BonusSettings

BonusCreator = Callable[[BonusType, Vector2], GameObject]
# True if nothing occupies the shape placed at the position.
AreaIsFree = Callable[[RectangleShape, Vector2], bool]


class BonusSpawner:
    """Owns the bonus schedule of one round: timing, how many, which type, where.

    Individual bonuses never create their replacements; the spawner alone
    decides. It is driven by the scene's frame time (no sleeps, no OS
    timers) with a single countdown:

    * the first bonus comes ``initial_delay`` after the round starts,
    * then one every ``spawn_interval`` while fewer than ``max_active``
      are in the arena (the countdown pauses while the arena is full),
    * when a bonus is collected or expires, the next one comes no sooner
      than ``respawn_delay`` (respawn after collection *and* expiration).

    Positions are drawn at random inside the arena (minus ``edge_margin``)
    and checked with ``area_is_free``, which the scene answers with the
    PhysicsSystem's own overlap query. The probe is the bonus collider
    grown by ``clearance`` on every side, so a bonus never appears under or
    against a tank, a wall or another bonus. At most ``spawn_attempts``
    positions are tried; if all are taken the spawn is skipped and retried
    after ``spawn_interval``, so a crowded arena can never hang the loop.

    Randomness comes from an injected ``random.Random``, so tests (and
    replays) can make every choice deterministic.

    One spawner per round: the Battlefield creates it when a round's fight
    starts and drops it (after ``remove_all``) when the fight stops, so a
    new round always starts with a fresh schedule and no old bonuses.
    """

    def __init__(
        self,
        settings: BonusSettings,
        world_size: Tuple[float, float],
        create: BonusCreator,
        area_is_free: AreaIsFree,
        rng: Optional[random.Random] = None,
    ) -> None:
        self._settings = settings
        self._create = create
        self._area_is_free = area_is_free
        self._rng = rng or random.Random()
        collider = settings.collider
        self._probe = RectangleShape(collider.width + 2 * settings.clearance, collider.height + 2 * settings.clearance)
        margin_x = settings.edge_margin + collider.width / 2
        margin_y = settings.edge_margin + collider.height / 2
        width, height = world_size
        self._x_range = (margin_x, width - margin_x)
        self._y_range = (margin_y, height - margin_y)
        self._bonuses: List[GameObject] = []
        self._time_until_spawn = settings.initial_delay

    @property
    def active_bonuses(self) -> Tuple[GameObject, ...]:
        return tuple(bonus for bonus in self._bonuses if not bonus.is_destroyed)

    @property
    def time_until_spawn(self) -> float:
        return self._time_until_spawn

    def update(self, delta_time: float) -> None:
        if not self._settings.enabled:
            return
        self._forget_removed_bonuses()
        if len(self._bonuses) >= self._settings.max_active:
            return
        self._time_until_spawn -= delta_time
        if self._time_until_spawn > TIME_EPSILON:
            return
        self._time_until_spawn = self._settings.spawn_interval
        position = self._find_free_position()
        if position is not None:
            self._bonuses.append(self._create(self._rng.choice(self._settings.pool), position))

    def remove_all(self) -> None:
        """Take every bonus out of the arena (e.g. when the round is decided)."""
        for bonus in self._bonuses:
            bonus.destroy()
        self._bonuses.clear()

    def _forget_removed_bonuses(self) -> None:
        remaining = [bonus for bonus in self._bonuses if not bonus.is_destroyed]
        if len(remaining) == len(self._bonuses):
            return
        was_full = len(self._bonuses) >= self._settings.max_active
        self._bonuses = remaining
        # A full arena paused the countdown, so the respawn delay starts now.
        # Otherwise the countdown is already running: it may only get longer.
        delay = self._settings.respawn_delay
        self._time_until_spawn = delay if was_full else max(self._time_until_spawn, delay)

    def _find_free_position(self) -> Optional[Vector2]:
        (left, right), (top, bottom) = self._x_range, self._y_range
        if left > right or top > bottom:
            return None  # the arena is smaller than its margins: nowhere to put a bonus
        for _ in range(self._settings.spawn_attempts):
            candidate = Vector2(self._rng.uniform(left, right), self._rng.uniform(top, bottom))
            if self._area_is_free(self._probe, candidate):
                return candidate
        return None
