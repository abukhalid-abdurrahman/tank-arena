import pytest

from resources.asset_catalog import IMAGE_CATALOGS, SoundId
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


def all_image_ids():
    return [image_id for catalog in IMAGE_CATALOGS for image_id in catalog]


def test_preload_tasks_cover_every_image_and_sound():
    resources = RecordingResources()

    for task in build_preload_tasks(resources, include_sounds=True):
        task.run()

    assert resources.requested == all_image_ids() + list(SoundId)


def test_sounds_are_skipped_when_audio_is_unavailable():
    resources = RecordingResources()

    for task in build_preload_tasks(resources, include_sounds=False):
        task.run()

    assert resources.requested == all_image_ids()
