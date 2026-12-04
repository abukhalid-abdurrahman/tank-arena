"""Loading scene exit rules, tested without a window.

``update`` uses only the preloader and elapsed time, so these tests skip
``on_enter`` (which fetches images and fonts) and need no display.
"""

import pytest

from resources.asset_preloader import AssetPreloader, LoadTask
from scenes.loading_scene import LoadingScene
from scenes.scene_id import SceneId
from settings import LoadingSettings

MIN_DURATION = 1.0
FRAME = 1 / 60
TARGET_FPS = 60
SCREEN_SIZE = (1280, 720)


class ManualPreloader:
    """Preloader stand-in whose completion is controlled by the test."""

    def __init__(self, is_complete=False):
        self.is_complete = is_complete
        self.total_count = 1
        self.load_calls = 0

    def load_for(self, time_budget):
        self.load_calls += 1


def make_scene(preloader, next_scene=SceneId.BATTLE, min_duration=MIN_DURATION):
    return LoadingScene(
        resources=None,
        preloader=preloader,
        settings=LoadingSettings(min_loading_duration=min_duration),
        screen_size=SCREEN_SIZE,
        target_fps=TARGET_FPS,
        next_scene=next_scene,
    )


def test_stays_while_loading_even_after_minimum_duration():
    scene = make_scene(ManualPreloader(is_complete=False))

    assert scene.update(MIN_DURATION * 2) is None


def test_stays_until_minimum_duration_even_when_loading_is_done():
    scene = make_scene(ManualPreloader(is_complete=True))

    assert scene.update(MIN_DURATION / 2) is None


def test_transitions_once_loading_is_done_and_minimum_duration_elapsed():
    scene = make_scene(ManualPreloader(is_complete=True))

    scene.update(MIN_DURATION / 2)

    assert scene.update(MIN_DURATION / 2) == SceneId.BATTLE


@pytest.mark.parametrize("next_scene", list(SceneId))
def test_transitions_to_the_scene_chosen_by_the_caller(next_scene):
    scene = make_scene(ManualPreloader(is_complete=True), next_scene=next_scene)

    assert scene.update(MIN_DURATION) == next_scene


def test_minimum_duration_does_not_delay_loading():
    log = []
    tasks = [LoadTask(label=f"asset-{index}", run=lambda index=index: log.append(index)) for index in range(5)]
    preloader = AssetPreloader(tasks)
    scene = make_scene(preloader)

    result = scene.update(0.0)

    # Instant tasks fit in the first frame's budget: everything is loaded
    # right away while the scene still waits for the minimum duration.
    assert preloader.is_complete
    assert log == [0, 1, 2, 3, 4]
    assert result is None


def test_preloader_is_not_called_after_loading_completes():
    preloader = ManualPreloader(is_complete=True)
    scene = make_scene(preloader)

    scene.update(FRAME)

    assert preloader.load_calls == 0


def test_zero_minimum_duration_leaves_as_soon_as_loading_is_done():
    scene = make_scene(ManualPreloader(is_complete=True), min_duration=0.0)

    assert scene.update(0.0) == SceneId.BATTLE
