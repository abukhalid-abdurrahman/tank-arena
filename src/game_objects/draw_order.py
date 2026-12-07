"""Depth sorting: in what order game objects are drawn so nearer things cover farther ones.

Tanks Arena is seen from above at a slight angle, like most top-down
games: the further *down* the screen something stands, the closer it is
to the viewer. "Y-sorting" draws objects in order of where they touch
the ground, so a tank north of a wall is drawn first and the wall then
hides the tank's lower part, while a tank south of the wall is drawn on
top of it.

Where an object "touches the ground" is the bottom edge of its world
bounds:

* an object with a collider: the bottom of the collider's box. It is the
  solid footprint, ignores transparent sprite padding, and follows the
  hull as it rotates,
* anything else: its position. Objects without a collider that need a
  different ground point (a wall row) are placed so their position *is*
  their ground point (see ``StaticImageComponent``).

Sorting never moves an object. The key is computed from the current
state each frame, and Python's sort is stable, so objects at exactly the
same depth keep the order they were added in (no flicker between them).
"""

from typing import Iterable, List, Tuple

from components.collider_component import ColliderComponent
from game_objects.game_object import GameObject, RenderLayer

DrawKey = Tuple[RenderLayer, float]


def depth_of(game_object: GameObject) -> float:
    """The world y-coordinate where the object stands on the ground."""
    if game_object.has_component(ColliderComponent):
        return game_object.get_component(ColliderComponent).world_bounds().bottom
    return game_object.transform.position.y


def draw_key(game_object: GameObject) -> DrawKey:
    """Layers first (ground decorations < world < effects), then depth within a layer."""
    return game_object.render_layer, depth_of(game_object)


def in_draw_order(game_objects: Iterable[GameObject]) -> List[GameObject]:
    return sorted(game_objects, key=draw_key)
