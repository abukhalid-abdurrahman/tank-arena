"""Leaves track imprints on the ground as its object travels."""

from typing import Optional

import pygame
from pygame.math import Vector2

from components.component import Component
from effects.ground_decals import GroundDecals


class TrackMarksComponent(Component):
    """Stamps a track imprint every ``spacing`` pixels the object actually travels.

    Marks are triggered by *distance travelled*, not by time or input:

    * a stationary tank (even one turning on the spot) leaves no new marks,
    * a tank shoved by another tank still leaves marks,
    * the trail density stays the same at any speed and any frame rate.

    The imprint is stamped under the tank's center with the tank's
    rotation. The tank covers it at first and reveals it as it drives
    on, so the trail appears behind the tank. Marks are baked into the
    shared GroundDecals layer, so they remain after the tank leaves.

    The component reads only the transform; it does not know about
    movement input or physics.
    """

    def __init__(self, ground: GroundDecals, stamp: pygame.Surface, spacing: float) -> None:
        super().__init__()
        self._ground = ground
        self._stamp = stamp
        self._spacing = spacing
        self._last_position: Optional[Vector2] = None
        self._distance_since_stamp = 0.0

    def update(self, delta_time: float) -> None:
        transform = self.game_object.transform
        position = transform.position
        if self._last_position is None:
            self._last_position = Vector2(position)
            return

        self._distance_since_stamp += position.distance_to(self._last_position)
        self._last_position.update(position)
        # Fast movement may cover several spacings in one frame; stamp once
        # and drop the rest (the imprints would overlap anyway).
        if self._distance_since_stamp >= self._spacing:
            self._distance_since_stamp %= self._spacing
            self._ground.stamp(self._stamp, position, transform.rotation)
