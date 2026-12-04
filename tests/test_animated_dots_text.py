import pytest

from ui.animated_dots_text import AnimatedDotsText

STEP = 0.4


@pytest.mark.parametrize(
    ("elapsed", "expected_text"),
    [
        (0.0, "Loading."),
        (0.39, "Loading."),
        (0.4, "Loading.."),
        (0.8, "Loading..."),
        (1.19, "Loading..."),
        # The cycle restarts. Sampled just past 1.2 because 0.4 * 3 is
        # 1.2000000000000002 in floating point, so exactly 1.2 still belongs
        # to the first cycle.
        (1.25, "Loading."),
        (2.0, "Loading.."),
    ],
)
def test_text_depends_on_elapsed_time(elapsed, expected_text):
    animation = AnimatedDotsText("Loading", step_interval=STEP)

    animation.update(elapsed)

    assert animation.text == expected_text


def test_animation_speed_is_independent_of_frame_rate():
    slow_frames = AnimatedDotsText("Loading", step_interval=STEP)
    fast_frames = AnimatedDotsText("Loading", step_interval=STEP)

    for _ in range(30):  # 1 second at 30 FPS
        slow_frames.update(1 / 30)
    for _ in range(144):  # 1 second at 144 FPS
        fast_frames.update(1 / 144)

    assert slow_frames.text == fast_frames.text == "Loading..."


def test_frames_list_every_possible_text_in_order():
    animation = AnimatedDotsText("Wait", step_interval=STEP, max_dots=3)

    assert animation.frames == ("Wait.", "Wait..", "Wait...")


def test_shown_text_is_always_one_of_the_frames():
    animation = AnimatedDotsText("Loading", step_interval=STEP)

    for _ in range(1000):
        animation.update(0.0137)
        assert animation.text in animation.frames
