"""Bonus spawning: timing, capacity, respawn delay and position selection, with fakes for the world."""

import random

import pytest
from pygame.math import Vector2

from bonuses.bonus_spawner import BonusSpawner
from bonuses.bonus_type import BonusType
from game_objects.game_object import GameObject
from settings import BonusSettings

WORLD_SIZE = (800, 600)
SETTINGS = BonusSettings(
    initial_delay=2.0,
    spawn_interval=3.0,
    respawn_delay=1.0,
    max_active=2,
    spawn_attempts=10,
    edge_margin=20.0,
    clearance=10.0,
)
FRAME = 0.25


class FakeWorld:
    """Records created bonuses and answers "is this spot free?" from a rule."""

    def __init__(self, is_free=lambda shape, center: True):
        self.created = []
        self.queries = []
        self._is_free = is_free

    def create(self, bonus_type, position):
        bonus = GameObject(position=position)
        self.created.append((bonus_type, Vector2(position), bonus))
        return bonus

    def area_is_free(self, shape, center):
        self.queries.append((shape, Vector2(center)))
        return self._is_free(shape, center)


def make_spawner(world, settings=SETTINGS, seed=1):
    return BonusSpawner(settings, WORLD_SIZE, world.create, world.area_is_free, random.Random(seed))


def run(spawner, seconds):
    for _ in range(round(seconds / FRAME)):
        spawner.update(FRAME)


def spawn_times(spawner, world, seconds, collect_after=None):
    """Seconds at which bonuses appeared; optionally destroy each one ``collect_after`` seconds later."""
    times, born = [], {}
    for frame in range(1, round(seconds / FRAME) + 1):
        now = frame * FRAME
        spawner.update(FRAME)
        for _, _, bonus in world.created[len(born):]:
            born[id(bonus)] = (now, bonus)
            times.append(now)
        if collect_after is not None:
            for birth, bonus in born.values():
                if not bonus.is_destroyed and now - birth >= collect_after:
                    bonus.destroy()
    return times


def test_first_bonus_appears_after_the_initial_delay():
    world = FakeWorld()
    spawner = make_spawner(world)

    run(spawner, 2.0 - FRAME)
    assert world.created == []
    run(spawner, FRAME)
    assert len(world.created) == 1


def test_bonuses_keep_coming_every_interval_up_to_the_maximum():
    world = FakeWorld()

    times = spawn_times(make_spawner(world), world, seconds=20.0)

    assert times == [2.0, 5.0]  # then the arena is full (max_active = 2) and nothing more appears


def test_after_a_bonus_is_removed_from_a_full_arena_the_next_waits_the_respawn_delay():
    world = FakeWorld()

    times = spawn_times(make_spawner(world), world, seconds=12.0, collect_after=4.0)

    # 2.0 and 5.0 fill the arena; the first is collected at 6.0, so the next comes exactly
    # respawn_delay later, at 7.0. The second is collected at 9.0 -> the next at 10.0.
    assert times[:4] == [2.0, 5.0, 7.0, 10.0]


def test_removal_never_shortens_a_running_countdown():
    world = FakeWorld()
    settings = BonusSettings(initial_delay=1.0, spawn_interval=3.0, respawn_delay=0.5, max_active=3)

    times = spawn_times(make_spawner(world, settings), world, seconds=4.5, collect_after=0.5)

    assert times == [1.0, 4.0]  # the quick collection at 1.5 does not pull the next spawn forward


def test_positions_stay_inside_the_arena_minus_margin_and_collider():
    world = FakeWorld()
    settings = BonusSettings(initial_delay=0.0, spawn_interval=FRAME, max_active=16, edge_margin=20.0)
    spawner = make_spawner(world, settings)

    run(spawner, 5.0)

    half_width, half_height = settings.collider.width / 2, settings.collider.height / 2
    assert len(world.created) == 16
    for _, position, _ in world.created:
        assert 20.0 + half_width <= position.x <= WORLD_SIZE[0] - 20.0 - half_width
        assert 20.0 + half_height <= position.y <= WORLD_SIZE[1] - 20.0 - half_height


def test_the_free_space_probe_is_the_collider_plus_clearance():
    world = FakeWorld()
    spawner = make_spawner(world)

    run(spawner, 2.0)

    shape, _ = world.queries[0]
    assert (shape.width, shape.height) == (SETTINGS.collider.width + 20, SETTINGS.collider.height + 20)


def test_occupied_spots_are_rejected_until_a_free_one_is_found():
    world = FakeWorld(is_free=lambda shape, center: center.x > 400)
    spawner = make_spawner(world)

    run(spawner, 2.0)

    (_, position, _), = world.created
    assert position.x > 400
    assert all(center.x <= 400 for _, center in world.queries[:-1])


def test_a_full_arena_gives_up_after_the_attempt_limit_and_retries_later():
    world = FakeWorld(is_free=lambda shape, center: False)
    spawner = make_spawner(world)

    run(spawner, 2.0)

    assert world.created == []
    assert len(world.queries) == SETTINGS.spawn_attempts
    assert spawner.time_until_spawn == SETTINGS.spawn_interval


def test_an_arena_smaller_than_its_margins_spawns_nothing_and_does_not_crash():
    world = FakeWorld()
    spawner = BonusSpawner(SETTINGS, (50, 50), world.create, world.area_is_free, random.Random(1))

    run(spawner, 10.0)

    assert world.created == [] and world.queries == []


def test_types_are_chosen_from_the_configured_pool():
    world = FakeWorld()
    settings = BonusSettings(initial_delay=0.0, spawn_interval=FRAME, max_active=16, pool=(BonusType.SHIELD,))

    run(make_spawner(world, settings), 4.0)

    assert {bonus_type for bonus_type, _, _ in world.created} == {BonusType.SHIELD}


def test_the_same_seed_gives_the_same_bonuses():
    first, second = FakeWorld(), FakeWorld()

    run(make_spawner(first, seed=7), 6.0)
    run(make_spawner(second, seed=7), 6.0)

    assert [(kind, position) for kind, position, _ in first.created] == [
        (kind, position) for kind, position, _ in second.created
    ]


def test_disabled_spawning_creates_nothing():
    world = FakeWorld()

    run(make_spawner(world, BonusSettings(enabled=False, initial_delay=0.0)), 30.0)

    assert world.created == []


def test_remove_all_takes_every_bonus_out_of_the_arena():
    world = FakeWorld()
    spawner = make_spawner(world)
    run(spawner, 5.0)

    spawner.remove_all()

    assert spawner.active_bonuses == ()
    assert all(bonus.is_destroyed for _, _, bonus in world.created)


@pytest.mark.parametrize("removed", [0, 1, 2])
def test_active_bonuses_ignore_removed_ones(removed):
    world = FakeWorld()
    spawner = make_spawner(world)
    run(spawner, 5.0)

    for _, _, bonus in world.created[:removed]:
        bonus.destroy()

    assert len(spawner.active_bonuses) == 2 - removed
