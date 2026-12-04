"""Incremental asset preloading for the loading screen.

Loading every asset in one blocking call would freeze the window: no frames
are drawn and the OS may report the game as "not responding". Instead the
work is split into small ``LoadTask`` steps that the loading screen runs in
per-frame time slices, so it keeps rendering while loading.
"""

import time
from dataclasses import dataclass
from functools import partial
from typing import Callable, List, Optional, Sequence

from resources.asset_catalog import IMAGE_CATALOGS, MusicId, SoundId
from resources.resource_manager import ResourceManager

COMPLETE_PROGRESS = 1.0


@dataclass(frozen=True)
class LoadTask:
    """One unit of loading work, with a human-readable label for progress display."""

    label: str
    run: Callable[[], object]


class AssetPreloader:
    """Runs a fixed sequence of load tasks one step at a time and reports progress."""

    def __init__(self, tasks: Sequence[LoadTask]) -> None:
        self._tasks = tuple(tasks)
        self._completed_count = 0

    @property
    def total_count(self) -> int:
        return len(self._tasks)

    @property
    def completed_count(self) -> int:
        return self._completed_count

    @property
    def is_complete(self) -> bool:
        return self._completed_count >= len(self._tasks)

    @property
    def progress(self) -> float:
        """Fraction of finished tasks in [0.0, 1.0]; an empty queue counts as complete."""
        if not self._tasks:
            return COMPLETE_PROGRESS
        return self._completed_count / len(self._tasks)

    @property
    def next_label(self) -> Optional[str]:
        """Label of the task that will run next, or None when loading is finished."""
        return None if self.is_complete else self._tasks[self._completed_count].label

    def load_next(self) -> Optional[LoadTask]:
        """Run the next task and return it, or return None if everything is loaded.

        A failing task raises and is *not* counted as completed, so loading
        never reports 100% while an asset is actually missing.
        """
        if self.is_complete:
            return None
        task = self._tasks[self._completed_count]
        task.run()
        self._completed_count += 1
        return task

    def load_for(self, time_budget: float, clock: Callable[[], float] = time.perf_counter) -> int:
        """Run tasks until ``time_budget`` seconds have passed or loading is done.

        Returns the number of tasks completed in this call.

        Why a time budget instead of "one task per frame": with a 60 FPS cap,
        one task per frame would limit loading to 60 assets per second, so
        the frame cap would slow down loading for no reason. A budget loads
        as much as fits in a slice of the frame and still leaves time to
        draw the frame. At least one task always runs, so loading progresses
        even when a single asset takes longer than the budget.

        ``clock`` is injectable so tests can simulate time deterministically.
        """
        started_at = clock()
        completed_before = self._completed_count
        while not self.is_complete:
            self.load_next()
            if clock() - started_at >= time_budget:
                break
        return self._completed_count - completed_before


def build_preload_tasks(resources: ResourceManager, include_sounds: bool) -> List[LoadTask]:
    """Describe which assets are warmed into the cache before gameplay starts.

    Images and sound effects are decoded up front because decoding them
    mid-game would cause visible stutter. Music is streamed from disk during
    playback, so preparing it means checking now that the track exists rather
    than discovering a missing file mid-game. Fonts are cheap to create and
    depend on the requested size, so they are created on demand.
    """
    image_tasks = [
        LoadTask(label=image_id.name, run=partial(resources.get_image, image_id))
        for catalog in IMAGE_CATALOGS
        for image_id in catalog
    ]
    sound_tasks = [
        LoadTask(label=sound_id.name, run=partial(resources.get_sound, sound_id)) for sound_id in SoundId
    ]
    music_tasks = [
        LoadTask(label=music_id.name, run=partial(resources.get_music_path, music_id)) for music_id in MusicId
    ]
    # Checking that a music file exists needs no audio device, so it always runs.
    return image_tasks + (sound_tasks if include_sounds else []) + music_tasks
