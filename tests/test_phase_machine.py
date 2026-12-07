"""The shared phase machine: legal transitions only, timed phases, a clock that restarts per phase."""

from enum import Enum, auto

import pytest

from state_machines.phase_machine import PhaseMachine, PhaseTransitionError, Timeout


class Light(Enum):
    RED = auto()
    GREEN = auto()
    YELLOW = auto()


TRANSITIONS = {
    Light.RED: frozenset({Light.GREEN}),
    Light.GREEN: frozenset({Light.YELLOW}),
    Light.YELLOW: frozenset({Light.RED}),
}


def traffic_light(**timeouts):
    return PhaseMachine("Light", Light.RED, TRANSITIONS, {Light[name]: timeout for name, timeout in timeouts.items()})


def test_a_listed_transition_is_entered_and_restarts_the_clock():
    machine = traffic_light()
    machine.update(3.0)

    assert machine.enter(Light.GREEN) is Light.GREEN
    assert (machine.phase, machine.time_in_phase) == (Light.GREEN, 0.0)


@pytest.mark.parametrize("requested", [Light.YELLOW, Light.RED], ids=["skipping a phase", "re-entering itself"])
def test_a_transition_missing_from_the_table_is_rejected_and_changes_nothing(requested):
    machine = traffic_light()

    with pytest.raises(PhaseTransitionError, match=f"Light cannot go from RED to {requested.name}"):
        machine.enter(requested)
    assert machine.phase is Light.RED


def test_a_timed_phase_ends_on_time_and_reports_the_phase_entered():
    machine = traffic_light(RED=Timeout(Light.GREEN, 1.0))

    assert [machine.update(0.25) for _ in range(4)] == [None, None, None, Light.GREEN]
    assert machine.time_in_phase == 0.0


def test_float_steps_that_add_up_to_the_duration_end_the_phase():
    machine = traffic_light(RED=Timeout(Light.GREEN, 0.3))

    entered = [machine.update(0.1) for _ in range(3)]

    assert entered[-1] is Light.GREEN


def test_a_huge_frame_moves_one_phase_at_a_time_without_carrying_time_over():
    machine = traffic_light(RED=Timeout(Light.GREEN, 1.0), GREEN=Timeout(Light.YELLOW, 1.0))

    assert machine.update(100.0) is Light.GREEN
    assert machine.time_left_in_phase == 1.0  # the extra 99 s did not leak into GREEN
    assert machine.update(100.0) is Light.YELLOW


def test_untimed_phases_count_time_but_never_end_by_themselves():
    machine = traffic_light()

    assert machine.update(50.0) is None
    assert (machine.time_in_phase, machine.time_left_in_phase) == (50.0, 0.0)
