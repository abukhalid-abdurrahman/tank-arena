import pygame

from components.component import Component
from game_objects.game_object import GameObject, RenderLayer
from game_objects.game_object_collection import GameObjectCollection


class UpdateCounter(Component):
    def __init__(self):
        super().__init__()
        self.updates = 0

    def update(self, delta_time):
        self.updates += 1


class SpawnOnFirstUpdate(Component):
    """Spawns a new object into the collection during its first update, like firing a shell."""

    def __init__(self, collection, spawned):
        super().__init__()
        self._collection = collection
        self._spawned = spawned
        self._has_spawned = False

    def update(self, delta_time):
        if not self._has_spawned:
            self._collection.add(self._spawned)
            self._has_spawned = True


def counted_object():
    game_object = GameObject()
    counter = game_object.add_component(UpdateCounter())
    return game_object, counter


def test_update_reaches_every_active_object():
    collection = GameObjectCollection()
    first, first_counter = counted_object()
    second, second_counter = counted_object()
    collection.add(first)
    collection.add(second)

    collection.update(0.016)

    assert (first_counter.updates, second_counter.updates) == (1, 1)


def test_destroyed_objects_are_removed_after_update():
    collection = GameObjectCollection()
    survivor = collection.add(GameObject())
    doomed = collection.add(GameObject())

    doomed.destroy()
    collection.update(0.016)

    assert list(collection) == [survivor]


def test_inactive_objects_stay_in_the_collection_without_updating():
    collection = GameObjectCollection()
    sleeper, counter = counted_object()
    collection.add(sleeper)

    sleeper.set_active(False)
    collection.update(0.016)

    assert len(collection) == 1
    assert counter.updates == 0


def test_object_spawned_during_update_starts_updating_next_frame():
    collection = GameObjectCollection()
    shell, shell_counter = counted_object()
    shooter = GameObject()
    shooter.add_component(SpawnOnFirstUpdate(collection, shell))
    collection.add(shooter)

    collection.update(0.016)
    assert shell_counter.updates == 0
    assert len(collection) == 2

    collection.update(0.016)
    assert shell_counter.updates == 1


def test_destroy_all_destroys_and_forgets_every_object():
    collection = GameObjectCollection()
    first = collection.add(GameObject())
    second = collection.add(GameObject())

    collection.destroy_all()

    assert len(collection) == 0
    assert first.is_destroyed and second.is_destroyed


class DrawOrderRecorder(Component):
    def __init__(self, name, drawn):
        super().__init__()
        self._name, self._drawn = name, drawn

    def render(self, surface):
        self._drawn.append(self._name)


class Pickup(GameObject):
    default_render_layer = RenderLayer.GROUND_DECORATIONS


def test_lower_render_layers_are_drawn_first_then_insertion_order_at_equal_depth():
    drawn = []
    collection = GameObjectCollection()
    for name, kind in (("tank", GameObject), ("bonus", Pickup), ("shell", GameObject), ("late bonus", Pickup)):
        collection.add(kind()).add_component(DrawOrderRecorder(name, drawn))

    collection.render(pygame.Surface((10, 10)))

    assert drawn == ["bonus", "late bonus", "tank", "shell"]


def test_adding_the_same_object_twice_registers_it_once():
    collection = GameObjectCollection()
    game_object = GameObject()

    collection.add(game_object)
    collection.add(game_object)

    assert len(collection) == 1

