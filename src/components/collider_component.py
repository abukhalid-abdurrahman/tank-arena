"""Physical collision footprint of a GameObject."""

from typing import Iterable

from pygame.math import Vector2

from components.component import Component
from components.rigid_body_component import RigidBodyComponent
from physics.collision_detection import Bounds, polygon_bounds
from physics.collision_layers import CollisionLayer, combine_layers
from physics.shapes import CollisionShape, PlacedShape, Polygon


class ColliderComponent(Component):
    """Where an object is solid, independent of how it looks.

    The collider is placed by the owner's transform: its local ``offset``
    turns with the object, and the shape rotates with it. It deliberately
    ignores the transform's *scale* and the sprite entirely. Sprites
    include transparent padding and barrels, while the collider should
    describe the hull, sized in world pixels.

    Static or dynamic is not a flag here: an owner with a RigidBodyComponent
    is dynamic, anything else is static (see ``is_static``).

    A *trigger* collider is detected and reported like any other, but the
    physics system never pushes anything apart because of it. Projectiles
    are triggers: a shell must not shove a tank, it reports the hit and
    lets combat code decide what happens.

    The shape is a rectangle for almost everything and a pixel mask for
    irregular obstacles (see ``physics.shapes``); the component treats both
    alike, and the PhysicsSystem picks the matching overlap test.
    """

    def __init__(
        self,
        shape: CollisionShape,
        layer: CollisionLayer,
        mask: Iterable[CollisionLayer],
        offset: Vector2 = Vector2(),
        is_trigger: bool = False,
    ) -> None:
        super().__init__()
        self.shape = shape
        self.layer = layer
        self.mask = combine_layers(mask)
        self.offset = Vector2(offset)
        self.is_trigger = is_trigger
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

    def placed_shape(self) -> PlacedShape:
        """The shape at its current world pose, for the narrow-phase test."""
        return PlacedShape(self.shape, self.world_center(), self.game_object.transform.rotation)

    def world_polygon(self) -> Polygon:
        """The shape's outline (for a pixel mask: its bounding rectangle) in world space."""
        return self.shape.world_polygon(self.world_center(), self.game_object.transform.rotation)

    def world_bounds(self) -> Bounds:
        """Axis-aligned box around the rotated shape, used for quick rejection and world edges."""
        return polygon_bounds(self.world_polygon())
