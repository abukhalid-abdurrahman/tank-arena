"""The generic game state machine: one active state, lifecycle order, validated and safely-timed switches."""

from enum import Enum, auto

import pygame
import pytest

from state_machines.game_state_machine import GameState, GameStateMachine
from state_machines.phase_machine import PhaseTransitionError


class Mode(Enum):
    TITLE = auto()
    PLAY = auto()
    HALT = auto()


class Command(Enum):
    GO = auto()
    HALT = auto()


TRANSITIONS = {
    Mode.TITLE: frozenset({Mode.PLAY}),
    Mode.PLAY: frozenset({Mode.HALT}),
    Mode.HALT: frozenset({Mode.PLAY}),
}


class Recorder(GameState):
    """Logs its lifecycle; its update and commands return whatever the test scripts."""

    def __init__(self, state_id, log, commands=None):
        self.state_id = state_id
        self._log = log
        self._commands = commands or {}
        self.next_from_update = None
        self.updates = []
        self.entered_from = []

    def enter(self, previous):
        self.entered_from.append(None if previous is None else previous.state_id)
        self._log.append(f"enter {self.state_id.name}")

    def exit(self):
        self._log.append(f"exit {self.state_id.name}")

    def handle_command(self, command):
        return self._commands.get(command)

    def update(self, delta_time):
        self.updates.append(delta_time)
        return self.next_from_update

    def render(self, surface):
        self._log.append(f"render {self.state_id.name}")


def build(initial=Mode.TITLE):
    log = []
    states = {
        Mode.TITLE: Recorder(Mode.TITLE, log, {Command.GO: Mode.PLAY, Command.HALT: Mode.HALT}),
        Mode.PLAY: Recorder(Mode.PLAY, log, {Command.HALT: Mode.HALT}),
        Mode.HALT: Recorder(Mode.HALT, log, {Command.HALT: Mode.PLAY}),
    }
    machine = GameStateMachine("Test flow", states.values(), TRANSITIONS, initial)
    return machine, states, log


def test_the_initial_state_is_entered_at_once_with_no_previous_state():
    machine, states, log = build()

    assert machine.current_id is Mode.TITLE
    assert log == ["enter TITLE"] and states[Mode.TITLE].entered_from == [None]


def test_only_the_active_state_is_updated_and_rendered():
    machine, states, log = build()

    machine.update(0.5)
    machine.render(pygame.Surface((1, 1)))

    assert states[Mode.TITLE].updates == [0.5]
    assert states[Mode.PLAY].updates == [] and states[Mode.HALT].updates == []
    assert log[-1] == "render TITLE"


def test_a_switch_requested_by_update_exits_the_old_state_then_enters_the_new_one():
    machine, states, log = build()
    states[Mode.TITLE].next_from_update = Mode.PLAY

    machine.update(0.1)

    assert machine.current_id is Mode.PLAY
    assert log == ["enter TITLE", "exit TITLE", "enter PLAY"]
    assert states[Mode.PLAY].entered_from == [Mode.TITLE]
    assert states[Mode.PLAY].updates == []  # the new state starts working on the next frame


def test_a_command_is_applied_at_the_start_of_the_next_update_not_on_the_spot():
    machine, states, _ = build()

    machine.handle_command(Command.GO)
    assert machine.current_id is Mode.TITLE

    machine.update(0.1)
    assert machine.current_id is Mode.PLAY
    assert states[Mode.TITLE].updates == [] and states[Mode.PLAY].updates == [0.1]


def test_only_the_first_request_of_a_frame_counts():
    machine, _, _ = build(initial=Mode.PLAY)

    machine.handle_command(Command.HALT)
    machine.handle_command(Command.HALT)  # the same press from a second player
    machine.update(0.1)

    assert machine.current_id is Mode.HALT


def test_a_transition_missing_from_the_table_is_refused_before_anything_is_exited():
    machine, _, log = build()
    machine.handle_command(Command.HALT)  # TITLE -> HALT is not in the table

    with pytest.raises(PhaseTransitionError, match="Test flow cannot go from TITLE to HALT"):
        machine.update(0.1)
    assert machine.current_id is Mode.TITLE and log == ["enter TITLE"]


def test_requesting_the_current_state_does_nothing():
    machine, states, log = build(initial=Mode.PLAY)
    states[Mode.PLAY].next_from_update = Mode.PLAY

    machine.update(0.1)

    assert log == ["enter PLAY"]


def test_shutdown_exits_the_active_state_once_and_stops_the_machine():
    machine, states, log = build()

    machine.shutdown()
    machine.shutdown()
    machine.handle_command(Command.GO)
    machine.update(0.1)

    assert log == ["enter TITLE", "exit TITLE"]
    assert states[Mode.TITLE].updates == []


def test_an_initial_state_without_a_state_object_is_refused():
    with pytest.raises(LookupError, match="no state PLAY"):
        GameStateMachine("Test flow", [Recorder(Mode.TITLE, [])], TRANSITIONS, Mode.PLAY)
