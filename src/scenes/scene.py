"""Common interface every scene implements."""

from abc import ABC, abstractmethod
from typing import Optional

import pygame

from resources.asset_catalog import MusicId
from scenes.scene_id import SceneId


class Scene(ABC):
    """One screen of the game (State pattern): it owns its own input, logic and drawing.

    Lifecycle, driven by ``SceneManager``:
        on_enter -> (handle_event* -> update -> render)* -> on_exit

    A scene never switches scenes itself. ``update`` returns the id of the
    scene to go to next, or None to stay. The manager makes the switch.
    So a scene only needs to know the *id* of its successor, never the other
    scene's class or dependencies, which keeps scenes decoupled and lets a
    test check a transition by checking a return value.

    Only ``render`` is abstract: the other hooks default to "do nothing"
    because many simple scenes need no setup, input or logic.

    ``music`` *declares* the track a scene wants (None = silence). The
    SceneManager applies it on every switch, so no scene starts or stops
    music itself, and the same track continues across scenes that share it.
    """

    music: Optional[MusicId] = None

    def on_enter(self) -> None:
        """Prepare the scene before its first frame (e.g. fetch and scale assets)."""

    def on_exit(self) -> None:
        """Clean up before the manager switches to another scene."""

    def handle_event(self, event: pygame.event.Event) -> None:
        """React to a single input event."""

    def update(self, delta_time: float) -> Optional[SceneId]:
        """Advance the scene by ``delta_time`` seconds; return the next scene's id to switch."""
        return None

    @abstractmethod
    def render(self, surface: pygame.Surface) -> None:
        """Draw the current state of the scene; must not change game state."""
