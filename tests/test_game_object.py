import pytest

from components.component import Component
from components.transform_component import TransformComponent
from game_objects.game_object import GameObject, GameObjectState


class RecordingComponent(Component):
    """Fake component that writes each lifecycle call into a shared journal."""

    def __init__(self, name, journal):
        super().__init__()
        self.name = name
        self.journal = journal

    def on_attach(self):
        self.journal.append(f"attach {self.name}")

    def update(self, delta_time):
        self.journal.append(f"update {self.name}")

    def render(self, surface):
        self.journal.append(f"render {self.name}")

    def on_destroy(self):
        self.journal.append(f"destroy {self.name}")


class OtherRecordingComponent(RecordingComponent):
    """A second component type, because a GameObject holds one component per type."""


def make_object_with_two_components(journal):
    game_object = GameObject()
    game_object.add_component(RecordingComponent("first", journal))
    game_object.add_component(OtherRecordingComponent("second", journal))
    return game_object


def test_every_game_object_gets_a_transform():
    game_object = GameObject(position=(5, 6), rotation=90, scale=(2, 2))

    assert game_object.get_component(TransformComponent) is game_object.transform
    assert tuple(game_object.transform.position) == (5, 6)
    assert game_object.transform.rotation == 90


def test_added_component_is_attached_and_retrievable_by_type():
    journal = []
    game_object = GameObject()

    component = game_object.add_component(RecordingComponent("first", journal))

    assert game_object.get_component(RecordingComponent) is component
    assert component.game_object is game_object
    assert journal == ["attach first"]


def test_missing_component_lookup_fails_clearly():
    game_object = GameObject()

    assert not game_object.has_component(RecordingComponent)
    with pytest.raises(LookupError, match="RecordingComponent"):
        game_object.get_component(RecordingComponent)


def test_second_component_of_same_type_is_rejected():
    game_object = GameObject()
    game_object.add_component(RecordingComponent("first", []))

    with pytest.raises(ValueError, match="already has"):
        game_object.add_component(RecordingComponent("again", []))


def test_component_cannot_belong_to_two_game_objects():
    component = RecordingComponent("shared", [])
    GameObject().add_component(component)

    with pytest.raises(RuntimeError, match="already attached"):
        GameObject().add_component(component)


def test_detached_component_has_no_owner():
    with pytest.raises(RuntimeError, match="not attached"):
        _ = RecordingComponent("loose", []).game_object


def test_components_update_and_render_in_insertion_order():
    journal = []
    game_object = make_object_with_two_components(journal)
    journal.clear()

    game_object.update(0.016)
    game_object.render(surface=None)

    assert journal == ["update first", "update second", "render first", "render second"]


def test_inactive_object_is_neither_updated_nor_rendered():
    journal = []
    game_object = make_object_with_two_components(journal)
    journal.clear()

    game_object.set_active(False)
    game_object.update(0.016)
    game_object.render(surface=None)

    assert game_object.state is GameObjectState.INACTIVE
    assert journal == []


def test_reactivated_object_updates_again():
    journal = []
    game_object = make_object_with_two_components(journal)
    game_object.set_active(False)
    journal.clear()

    game_object.set_active(True)
    game_object.update(0.016)

    assert journal == ["update first", "update second"]


def test_destroy_cleans_up_components_in_reverse_order_once():
    journal = []
    game_object = make_object_with_two_components(journal)
    journal.clear()

    game_object.destroy()
    game_object.destroy()

    assert game_object.is_destroyed
    assert journal == ["destroy second", "destroy first"]


def test_destroyed_object_cannot_be_reactivated_or_extended():
    game_object = GameObject()
    game_object.destroy()

    game_object.set_active(True)

    assert game_object.state is GameObjectState.DESTROYED
    with pytest.raises(RuntimeError, match="destroyed"):
        game_object.add_component(RecordingComponent("late", []))


class FixedStepRecorder(Component):
    """Records fixed steps and activation changes."""

    def __init__(self):
        super().__init__()
        self.steps = []
        self.activation_changes = []

    def fixed_update(self, step):
        self.steps.append(step)

    def on_active_changed(self, active):
        self.activation_changes.append(active)


def test_fixed_update_reaches_components_only_while_active():
    game_object = GameObject()
    recorder = game_object.add_component(FixedStepRecorder())

    game_object.fixed_update(0.01)
    game_object.set_active(False)
    game_object.fixed_update(0.01)

    assert recorder.steps == [0.01]


def test_components_hear_about_real_activation_changes_only():
    game_object = GameObject()
    recorder = game_object.add_component(FixedStepRecorder())

    game_object.set_active(True)  # already active: no change
    game_object.set_active(False)
    game_object.set_active(False)
    game_object.set_active(True)
    game_object.destroy()
    game_object.set_active(False)  # destroyed: ignored

    assert recorder.activation_changes == [False, True]
