import pytest

from physics.fixed_timestep import FixedTimestep

STEP = 0.01


@pytest.mark.parametrize(
    ("frame_time", "expected_steps"),
    [
        pytest.param(0.0, 0, id="no time passed"),
        pytest.param(0.005, 0, id="less than one step"),
        pytest.param(0.01, 1, id="exactly one step"),
        pytest.param(0.035, 3, id="several steps"),
    ],
)
def test_runs_whole_steps_for_the_elapsed_time(frame_time, expected_steps):
    assert FixedTimestep(STEP, max_substeps=10).advance(frame_time) == expected_steps


def test_leftover_time_carries_into_the_next_frame():
    timestep = FixedTimestep(STEP, max_substeps=10)

    steps = [timestep.advance(0.006) for _ in range(5)]

    # 0.006 per frame: 0.006, 0.012, 0.018, 0.024, 0.030 accumulated in total.
    assert steps == [0, 1, 0, 1, 1]


def test_total_steps_match_total_time_regardless_of_frame_rate():
    fast, slow = FixedTimestep(STEP, max_substeps=10), FixedTimestep(STEP, max_substeps=10)

    fast_steps = sum(fast.advance(1 / 200) for _ in range(200))
    slow_steps = sum(slow.advance(1 / 25) for _ in range(25))

    # One second of time is 100 steps, give or take float rounding on the final step.
    assert abs(fast_steps - 100) <= 1 and abs(slow_steps - 100) <= 1


def test_a_long_stall_is_capped_and_the_backlog_dropped():
    timestep = FixedTimestep(STEP, max_substeps=4)

    assert timestep.advance(1.0) == 4
    # The remaining 0.96 s were dropped, so the next normal frame is normal again.
    assert timestep.advance(STEP) <= 2
