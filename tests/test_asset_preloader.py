import pytest

from resources.asset_catalog import IMAGE_CATALOGS, MusicId, SoundId
from resources.asset_preloader import AssetPreloader, LoadTask, build_preload_tasks


def make_tasks(count, log):
    return [LoadTask(label=f"asset-{index}", run=lambda index=index: log.append(index)) for index in range(count)]


def test_tasks_run_one_at_a_time_in_order():
    log = []
    preloader = AssetPreloader(make_tasks(3, log))

    preloader.load_next()
    assert log == [0]

    preloader.load_next()
    preloader.load_next()
    assert log == [0, 1, 2]


@pytest.mark.parametrize(
    ("steps", "expected_progress"),
    [(0, 0.0), (1, 0.25), (2, 0.5), (4, 1.0)],
)
def test_progress_reflects_completed_tasks(steps, expected_progress):
    preloader = AssetPreloader(make_tasks(4, []))

    for _ in range(steps):
        preloader.load_next()

    assert preloader.progress == pytest.approx(expected_progress)


def test_preloader_is_complete_after_last_task():
    preloader = AssetPreloader(make_tasks(2, []))

    preloader.load_next()
    assert not preloader.is_complete

    preloader.load_next()
    assert preloader.is_complete
    assert preloader.next_label is None


def test_load_next_after_completion_does_nothing():
    log = []
    preloader = AssetPreloader(make_tasks(1, log))
    preloader.load_next()

    assert preloader.load_next() is None
    assert log == [0]


def test_empty_preloader_is_immediately_complete():
    preloader = AssetPreloader([])

    assert preloader.is_complete
    assert preloader.progress == 1.0


def test_next_label_names_the_upcoming_task():
    preloader = AssetPreloader(make_tasks(2, []))

    assert preloader.next_label == "asset-0"
    preloader.load_next()
    assert preloader.next_label == "asset-1"


def test_failing_task_is_not_counted_as_completed():
    def broken():
        raise RuntimeError("missing file")

    preloader = AssetPreloader([LoadTask(label="broken", run=broken)])

    with pytest.raises(RuntimeError):
        preloader.load_next()

    assert preloader.completed_count == 0
    assert not preloader.is_complete


class RecordingResources:
    """Stands in for ResourceManager so task building is tested without pygame."""

    def __init__(self):
        self.requested = []

    def get_image(self, image_id):
        self.requested.append(image_id)

    def get_sound(self, sound_id):
        self.requested.append(sound_id)

    def get_music_path(self, music_id):
        self.requested.append(music_id)


def all_image_ids():
    return [image_id for catalog in IMAGE_CATALOGS for image_id in catalog]


def test_preload_tasks_cover_every_image_sound_and_music_track():
    resources = RecordingResources()

    for task in build_preload_tasks(resources, include_sounds=True):
        task.run()

    assert resources.requested == all_image_ids() + list(SoundId) + list(MusicId)


def test_sounds_are_skipped_but_music_is_still_verified_without_audio():
    resources = RecordingResources()

    for task in build_preload_tasks(resources, include_sounds=False):
        task.run()

    assert resources.requested == all_image_ids() + list(MusicId)


class FakeClock:
    """Each reading advances time by a fixed step, simulating tasks that take time."""

    def __init__(self, seconds_per_reading):
        self._now = 0.0
        self._step = seconds_per_reading

    def __call__(self):
        current = self._now
        self._now += self._step
        return current


def test_load_for_runs_tasks_until_time_budget_is_spent():
    log = []
    preloader = AssetPreloader(make_tasks(10, log))

    # Each clock reading advances 1 ms, so a 3 ms budget fits three tasks.
    completed = preloader.load_for(0.003, clock=FakeClock(0.001))

    assert completed == 3
    assert log == [0, 1, 2]


def test_load_for_always_runs_at_least_one_task():
    preloader = AssetPreloader(make_tasks(5, []))

    completed = preloader.load_for(0.0, clock=FakeClock(1.0))

    assert completed == 1


def test_load_for_stops_when_everything_is_loaded():
    preloader = AssetPreloader(make_tasks(2, []))

    assert preloader.load_for(10.0, clock=FakeClock(0.0001)) == 2
    assert preloader.is_complete
    assert preloader.load_for(10.0) == 0
