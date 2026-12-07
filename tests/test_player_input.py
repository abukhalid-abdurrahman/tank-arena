import pytest

from input_system.actions import InputAction, InputEvent, InputEventType
from input_system.player_input import PlayerInput

MOVE, ROTATE, SHOOT = InputAction.MOVE, InputAction.ROTATE, InputAction.SHOOT


def recording_player(player_id=1):
    player = PlayerInput(player_id)
    events = []
    player.subscribe(events.append)
    return player, events


def test_button_press_and_release_publish_one_event_each():
    player, events = recording_player()

    player.apply({SHOOT: 1.0})
    player.apply({SHOOT: 1.0})  # still held: no repeated event
    player.apply({SHOOT: 0.0})

    assert events == [
        InputEvent(1, SHOOT, InputEventType.PRESSED, 1.0),
        InputEvent(1, SHOOT, InputEventType.RELEASED, 0.0),
    ]


def test_is_pressed_reflects_current_button_state():
    player = PlayerInput(1)

    player.apply({SHOOT: 1.0})
    assert player.is_pressed(SHOOT)

    player.apply({})
    assert not player.is_pressed(SHOOT)


def test_axis_value_stays_available_while_unchanged():
    player, events = recording_player()

    player.apply({MOVE: 1.0})
    player.apply({MOVE: 1.0})
    player.apply({MOVE: 1.0})

    # Only one event, but polling keeps returning the held value every frame.
    assert len(events) == 1
    assert player.get_axis(MOVE) == 1.0


@pytest.mark.parametrize(
    ("sequence", "expected_published"),
    [
        ([0.5], [0.5]),
        ([0.5, 0.505], [0.5]),  # tiny drift is not published
        ([0.5, 0.505, 0.52], [0.5, 0.52]),  # accumulated change is
        ([0.995, 1.0], [0.995, 1.0]),  # reaching full deflection always is
        ([0.5, 0.495, 0.0], [0.5, 0.0]),  # returning to rest always is, however small the step
        ([-0.3, 0.3], [-0.3, 0.3]),
    ],
    ids=["first change", "drift ignored", "drift accumulates", "max landmark", "rest landmark", "reversal"],
)
def test_axis_change_publishing_policy(sequence, expected_published):
    player, events = recording_player()

    for value in sequence:
        player.apply({ROTATE: value})

    assert [event.value for event in events] == pytest.approx(expected_published)
    assert all(event.event_type is InputEventType.AXIS_CHANGED for event in events)
    assert player.get_axis(ROTATE) == pytest.approx(sequence[-1])


def test_actions_missing_from_a_frame_are_released():
    player, events = recording_player()
    player.apply({MOVE: -1.0, SHOOT: 1.0})
    events.clear()

    player.apply({})

    assert [(event.action, event.event_type) for event in events] == [
        (MOVE, InputEventType.AXIS_CHANGED),
        (SHOOT, InputEventType.RELEASED),
    ]
    assert player.get_axis(MOVE) == 0.0


@pytest.mark.parametrize(
    ("query", "action"),
    [("get_axis", SHOOT), ("is_pressed", MOVE)],
    ids=["axis of a button", "press of an axis"],
)
def test_reading_an_action_as_the_wrong_type_fails_loudly(query, action):
    with pytest.raises(ValueError, match="action"):
        getattr(PlayerInput(1), query)(action)


def test_unsubscribed_listener_receives_nothing():
    player, events = recording_player()
    player.unsubscribe(events.append)

    player.apply({SHOOT: 1.0})

    assert events == []


def test_listener_may_unsubscribe_while_handling_an_event():
    player = PlayerInput(1)
    received = []

    def one_shot(event):
        received.append(event)
        player.unsubscribe(one_shot)

    player.subscribe(one_shot)
    player.apply({MOVE: 1.0, SHOOT: 1.0})

    assert [event.action for event in received] == [MOVE]


def test_players_have_independent_state_and_listeners():
    first, first_events = recording_player(player_id=1)
    second, second_events = recording_player(player_id=2)

    first.apply({SHOOT: 1.0})

    assert first.is_pressed(SHOOT) and not second.is_pressed(SHOOT)
    assert [event.player_id for event in first_events] == [1]
    assert second_events == []


# --- A press used by a menu does not also act in the game ---------------------------


def test_a_suppressed_button_reads_released_until_it_is_let_go():
    player = PlayerInput(1)
    player.apply({SHOOT: 1.0})

    player.suppress_held_buttons()
    player.apply({SHOOT: 1.0})
    held_after_suppressing = player.is_pressed(SHOOT)
    player.apply({})
    player.apply({SHOOT: 1.0})

    assert held_after_suppressing is False
    assert player.is_pressed(SHOOT)  # pressed again: works as usual


def test_suppressing_affects_only_buttons_held_at_that_moment():
    player = PlayerInput(1)
    player.apply({MOVE: 1.0})

    player.suppress_held_buttons()
    player.apply({MOVE: 1.0, SHOOT: 1.0})

    assert player.is_pressed(SHOOT) and player.get_axis(MOVE) == 1.0
