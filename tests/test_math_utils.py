import pytest

from math_utils import move_towards, sign


@pytest.mark.parametrize(
    ("current", "target", "max_delta", "expected"),
    [
        pytest.param(0, 10, 3, 3, id="steps up by max delta"),
        pytest.param(10, 0, 3, 7, id="steps down by max delta"),
        pytest.param(9, 10, 3, 10, id="lands exactly on target instead of overshooting"),
        pytest.param(5, 5, 3, 5, id="already at target"),
        pytest.param(-2, 2, 10, 2, id="crosses zero within one step"),
        pytest.param(4, 10, 0, 4, id="zero delta changes nothing"),
    ],
)
def test_move_towards(current, target, max_delta, expected):
    assert move_towards(current, target, max_delta) == expected


@pytest.mark.parametrize(("value", "expected"), [(-3.5, -1), (0.0, 0), (0.001, 1)])
def test_sign(value, expected):
    assert sign(value) == expected
