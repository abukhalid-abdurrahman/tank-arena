import pytest

from combat.cooldown import Cooldown

STEP = 1 / 120


def test_new_cooldown_is_ready():
    assert Cooldown(0.5).is_ready


def test_started_cooldown_is_not_ready_until_its_duration_has_passed():
    cooldown = Cooldown(0.5)
    cooldown.start()

    cooldown.tick(0.49)
    assert not cooldown.is_ready

    cooldown.tick(0.01)
    assert cooldown.is_ready


def test_many_small_steps_add_up_exactly_despite_float_rounding():
    cooldown = Cooldown(0.5)
    cooldown.start()

    for _ in range(60):  # 60 * 1/120 s = 0.5 s
        cooldown.tick(STEP)

    assert cooldown.is_ready


def test_remaining_never_goes_negative():
    cooldown = Cooldown(0.2)
    cooldown.start()

    cooldown.tick(5.0)

    assert cooldown.remaining == 0.0


def test_zero_duration_is_always_ready():
    cooldown = Cooldown(0.0)
    cooldown.start()

    assert cooldown.is_ready


def test_negative_duration_is_rejected():
    with pytest.raises(ValueError, match="cannot be negative"):
        Cooldown(-1.0)
