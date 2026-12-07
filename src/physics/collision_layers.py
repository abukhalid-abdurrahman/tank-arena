"""Collision layers: which kinds of objects may collide with which."""

from enum import Flag, auto
from functools import reduce
from operator import or_
from typing import Iterable


class CollisionLayer(Flag):
    """What an object *is*, for collision filtering.

    A collider has one layer and a mask, the set of layers it collides
    with. Two colliders interact only if each one's mask contains the
    other's layer, so a pair is never half-colliding. ``BOUNDARY`` is the
    world edge: only colliders with BOUNDARY in their mask are kept
    inside the world.

    ``Flag`` (bit flags) makes masks cheap: ``mask & layer`` is one
    integer operation in the collision loop.
    """

    NONE = 0
    TANK = auto()
    OBSTACLE = auto()
    PROJECTILE = auto()
    BOUNDARY = auto()
    BONUS = auto()


def combine_layers(layers: Iterable[CollisionLayer]) -> CollisionLayer:
    """Turn a list of layers (as written in config) into a single mask."""
    return reduce(or_, layers, CollisionLayer.NONE)
