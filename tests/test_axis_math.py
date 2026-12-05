import pytest

from input_system.axis_math import apply_dead_zone, digital_axis, shape_analog, strongest

DEAD_ZONE = 0.2


@pytest.mark.parametrize(
    ("positive", "negative", "expected"),
    [(False, False, 0.0), (True, False, 1.0), (False, True, -1.0), (True, True, 0.0)],
    ids=["neither", "positive only", "negative only", "both cancel out"],
)
def test_digital_axis_from_opposing_buttons(positive, negative, expected):
    assert digital_axis(positive, negative) == expected


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        (0.0, 0.0),
        (0.05, 0.0),  # stick noise at rest
        (-0.2, 0.0),  # exactly on the dead-zone edge
        (0.6, 0.5),  # rescaled: (0.6 - 0.2) / 0.8
        (-0.6, -0.5),  # symmetric for the negative direction
        (1.0, 1.0),  # full deflection still reaches 1
        (-1.0, -1.0),
    ],
)
def test_dead_zone_removes_noise_and_rescales(raw, expected):
    assert apply_dead_zone(raw, DEAD_ZONE) == pytest.approx(expected)


def test_dead_zone_output_is_continuous_just_past_the_edge():
    assert apply_dead_zone(DEAD_ZONE + 0.001, DEAD_ZONE) == pytest.approx(0.00125)


@pytest.mark.parametrize(
    ("raw", "sensitivity", "expected"),
    [(0.6, 1.0, 0.5), (0.6, 1.5, 0.75), (0.6, 3.0, 1.0), (-0.6, 3.0, -1.0), (0.1, 5.0, 0.0)],
    ids=["neutral", "amplified", "clamped high", "clamped low", "dead zone before sensitivity"],
)
def test_shape_analog_applies_sensitivity_and_clamps(raw, sensitivity, expected):
    assert shape_analog(raw, DEAD_ZONE, sensitivity) == pytest.approx(expected)


@pytest.mark.parametrize(
    ("values", "expected"),
    [((0.0, 0.3), 0.3), ((1.0, 0.0), 1.0), ((-0.8, 0.5), -0.8), ((), 0.0)],
    ids=["stick only", "dpad over resting stick", "largest magnitude wins", "no sources"],
)
def test_strongest_source_wins(values, expected):
    assert strongest(values) == expected
