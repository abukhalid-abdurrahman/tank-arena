"""The reusable countdown: delta-time driven, completes exactly once, can be cancelled."""

import pytest

from state_machines.countdown import Countdown, CountdownState


def test_a_new_countdown_has_its_whole_duration_left():
    countdown = Countdown(3.0)

    assert (countdown.duration, countdown.remaining, countdown.state) == (3.0, 3.0, CountdownState.RUNNING)


@pytest.mark.parametrize(
    "steps, remaining",
    [((0.5,), 2.5), ((1 / 60,) * 60, 2.0), ((1.0, 1.5), 0.5)],
    ids=["one step", "sixty frames", "uneven frames"],
)
def test_time_runs_down_by_delta_time(steps, remaining):
    countdown = Countdown(3.0)

    for step in steps:
        countdown.update(step)

    assert countdown.remaining == pytest.approx(remaining)


def test_it_completes_on_the_update_that_reaches_zero_and_only_then():
    countdown = Countdown(1.0)

    reports = [countdown.update(0.25) for _ in range(6)]

    assert reports == [False, False, False, True, False, False]
    assert (countdown.state, countdown.remaining) == (CountdownState.COMPLETED, 0.0)


def test_float_frames_that_add_up_to_the_duration_complete_it():
    countdown = Countdown(0.3)

    assert [countdown.update(0.1) for _ in range(3)] == [False, False, True]


def test_overshooting_frame_completes_once_with_nothing_left():
    countdown = Countdown(1.0)

    assert countdown.update(5.0) is True and countdown.remaining == 0.0


def test_a_zero_countdown_completes_on_its_first_update():
    assert Countdown(0.0).update(0.0) is True


def test_a_cancelled_countdown_never_completes_and_keeps_its_remaining_time():
    countdown = Countdown(1.0)
    countdown.update(0.4)

    countdown.cancel()

    assert countdown.update(10.0) is False
    assert (countdown.state, countdown.remaining) == (CountdownState.CANCELLED, pytest.approx(0.6))


def test_a_completed_countdown_cannot_be_cancelled_afterwards():
    countdown = Countdown(0.1)
    countdown.update(0.1)

    countdown.cancel()

    assert countdown.state is CountdownState.COMPLETED


def test_without_updates_nothing_changes():
    # Pausing the game simply stops calling update: the countdown is frozen.
    countdown = Countdown(2.0)
    countdown.update(0.5)

    assert countdown.remaining == 1.5 and countdown.is_running


def test_a_negative_duration_is_refused():
    with pytest.raises(ValueError, match="negative"):
        Countdown(-1.0)
