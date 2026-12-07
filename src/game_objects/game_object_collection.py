"""The set of GameObjects that live in a scene."""

from typing import Iterator, List

import pygame

from game_objects.draw_order import in_draw_order
from game_objects.game_object import GameObject


class GameObjectCollection:
    """Owns a scene's game objects: updates and renders them, and removes destroyed ones.

    Scenes coordinate objects through this class instead of each scene
    repeating the same loops and removal rules.

    Destroyed objects are removed *after* the update pass rather than in the
    middle of it. Removing items from a list while iterating over it skips
    elements, and a tank destroyed by a shell mid-frame must not break the
    loop that is updating the shell.
    """

    def __init__(self) -> None:
        self._game_objects: List[GameObject] = []

    def add(self, game_object: GameObject) -> GameObject:
        # Adding twice would update and draw the object twice per frame.
        if game_object not in self._game_objects:
            self._game_objects.append(game_object)
        return game_object

    def fixed_update(self, step: float) -> None:
        """Advance every object by one fixed physics step (see Component.fixed_update)."""
        for game_object in tuple(self._game_objects):
            game_object.fixed_update(step)

    def update(self, delta_time: float) -> None:
        # Iterate over a snapshot: objects spawned during this update (e.g. a
        # shell fired this frame) start updating on the next frame.
        for game_object in tuple(self._game_objects):
            game_object.update(delta_time)
        self._remove_destroyed()

    def render(self, surface: pygame.Surface) -> None:
        """Draw every object by layer and depth, then every overlay above all of them.

        The overlay pass runs after the whole world is drawn, so a health
        bar is never covered by a wall or an explosion standing in front
        of its tank.
        """
        ordered = in_draw_order(self._game_objects)
        for game_object in ordered:
            game_object.render(surface)
        for game_object in ordered:
            game_object.render_overlay(surface)

    def destroy_all(self) -> None:
        """Destroy and forget every object, e.g. when the scene is left."""
        for game_object in self._game_objects:
            game_object.destroy()
        self._game_objects.clear()

    def _remove_destroyed(self) -> None:
        self._game_objects = [game_object for game_object in self._game_objects if not game_object.is_destroyed]

    def __iter__(self) -> Iterator[GameObject]:
        return iter(tuple(self._game_objects))

    def __len__(self) -> int:
        return len(self._game_objects)
