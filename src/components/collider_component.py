"""Physical collision footprint of a GameObject."""

from typing import Iterable

from pygame.math import Vector2

from components.component import Component
from components.rigid_body_component import RigidBodyComponent
from physics.collision_detection import Bounds, polygon_bounds
from physics.collision_layers import CollisionLayer, combine_layers
from physics.shapes import Polygon, RectangleShape


class ColliderComponent(Component):
    """Where an object is solid, independent of how it looks.

    The collider is placed by the owner's transform: its local ``offset``
    turns with the object, and the shape rotates with it. It deliberately
    ignores the transform's *scale* and the sprite entirely. Sprites
    include transparent padding and barrels, while the collider should
    describe the hull, sized in world pixels.

    Static or dynamic is not a flag here: an owner with a RigidBodyComponent
    is dynamic, anything else is static (see ``is_static``).
    """

    def __init__(
        self,
        shape: RectangleShape,
        layer: CollisionLayer,
        mask: Iterable[CollisionLayer],
        offset: Vector2 = Vector2(),
    ) -> None:
        super().__init__()
        self.shape = shape
        self.layer = layer
        self.mask = combine_layers(mask)
        self.offset = Vector2(offset)
        self.enabled = True

    @property
    def is_static(self) -> bool:
        return not self.game_object.has_component(RigidBodyComponent)

    def interacts_with(self, other: "ColliderComponent") -> bool:
        """Both colliders must want each other; a one-sided mask never produces a collision."""
        return bool(self.mask & other.layer) and bool(other.mask & self.layer)

    def collides_with_boundary(self) -> bool:
        return bool(self.mask & CollisionLayer.BOUNDARY)

    def world_center(self) -> Vector2:
        transform = self.game_object.transform
        return transform.position + self.offset.rotate(transform.rotation)

    def world_polygon(self) -> Polygon:
        return self.shape.world_polygon(self.world_center(), self.game_object.transform.rotation)

    def world_bounds(self) -> Bounds:
        """Axis-aligned box around the rotated shape, used for quick rejection and world edges."""
        return polygon_bounds(self.world_polygon())
