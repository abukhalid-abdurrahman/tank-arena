"""Incremental asset preloading for the loading screen.

Loading every asset in one blocking call would freeze the window: no frames
are drawn and the OS may report the game as "not responding". Instead the
work is split into small ``LoadTask`` steps. The game loop runs one step per
frame, so the loading screen can keep rendering and show real progress.
"""

from dataclasses import dataclass
from functools import partial
from typing import Callable, List, Optional, Sequence

from resources.asset_catalog import IMAGE_CATALOGS, SoundId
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


def build_preload_tasks(resources: ResourceManager, include_sounds: bool) -> List[LoadTask]:
    """Describe which assets are warmed into the cache before gameplay starts.

    Images and sound effects are preloaded because decoding them mid-game
    would cause visible stutter. Fonts are cheap to create and depend on the
    requested size, and music is streamed, so both are resolved on demand.
    """
    image_tasks = [
        LoadTask(label=image_id.name, run=partial(resources.get_image, image_id))
        for catalog in IMAGE_CATALOGS
        for image_id in catalog
    ]
    sound_tasks = [
        LoadTask(label=sound_id.name, run=partial(resources.get_sound, sound_id)) for sound_id in SoundId
    ]
    return image_tasks + (sound_tasks if include_sounds else [])
