"""The PhysicsSystem: moves dynamic bodies and keeps colliders from overlapping."""

from dataclasses import dataclass
from itertools import combinations
from typing import List, Optional, Tuple

from pygame.math import Vector2

from components.collider_component import ColliderComponent
from components.rigid_body_component import RigidBodyComponent
from game_objects.game_object import GameObject
from physics.collision_detection import Contact, contact_point, detect_polygon_collision, polygon_bounds
from physics.collision_event import CollisionEvent
from physics.collision_layers import CollisionLayer
from physics.collision_response import remove_velocity_into, resolve_contact
from physics.shapes import RectangleShape
from physics.world_bounds import WorldBounds


@dataclass(frozen=True)
class Collision:
    """A pair that overlapped during the last step, before it was resolved."""

    first: GameObject
    second: GameObject
    contact: Contact
    point: Vector2


class PhysicsSystem:
    """Simulates every registered GameObject that has a ColliderComponent.

    It works only with components (transform, rigid body, collider) and
    knows nothing about what an object *is*. Tanks, walls and future
    projectiles are all just colliders, some with bodies.

    One ``step(dt)``:

    1. **Integrate**: move and turn each dynamic body by its velocity.
    2. **Solve**: for several iterations, resolve every overlapping pair,
       then push dynamic bodies back inside the world bounds. Repeating
       lets chains settle: a tank pushed into another tank that is
       pressed against the window edge. Bounds run last in each pass, so
       the final result is always inside the world. Pairs involving a
       *trigger* collider are reported but never pushed apart.
    3. **Notify**: every pair found in the first pass is sent to both
       objects (``GameObject.handle_collision`` -> ``Component.on_collision``).
       Physics only says *who touched whom*; what that means (damage, a
       pickup, a sound) is decided by the objects' own components. That
       keeps game rules out of this class (Observer pattern).

    Pairs are checked all-against-all (O(n^2)). With two tanks and a
    handful of future obstacles that costs nothing. A spatial grid
    would only pay off with many more objects, so it is left out until
    measurements call for it.
    """

    def __init__(self, solver_iterations: int, restitution: float, bounds: Optional[WorldBounds] = None) -> None:
        self._solver_iterations = solver_iterations
        self._restitution = restitution
        self._bounds = bounds
        self._objects: List[GameObject] = []
        self._collisions: Tuple[Collision, ...] = ()

    def add(self, game_object: GameObject) -> None:
        """Register an object; it must have a ColliderComponent."""
        game_object.get_component(ColliderComponent)  # fail early with a clear error if missing
        if game_object not in self._objects:
            self._objects.append(game_object)

    def remove(self, game_object: GameObject) -> None:
        if game_object in self._objects:
            self._objects.remove(game_object)

    @property
    def collisions(self) -> Tuple[Collision, ...]:
        """Pairs found overlapping during the most recent step (first solver pass)."""
        return self._collisions

    def step(self, dt: float) -> None:
        # Destroyed objects leave the simulation automatically. Whoever
        # destroys a tank does not need to know physics exists.
        self._purge_destroyed()
        active_objects = [game_object for game_object in self._objects if game_object.is_active]

        # A disabled collider still moves, it just stops colliding (e.g. a ghost power-up).
        for game_object in active_objects:
            self._integrate(game_object, dt)

        participants = [
            game_object for game_object in active_objects if game_object.get_component(ColliderComponent).enabled
        ]

        collisions: List[Collision] = []
        for iteration in range(self._solver_iterations):
            resolved = self._resolve_pairs(participants)
            if iteration == 0:
                collisions = resolved
            self._resolve_bounds(participants)
        self._collisions = tuple(collisions)
        self._notify(self._collisions)
        # Objects destroyed by a collision (a shell that hit) leave right away,
        # so nothing outside sees a dead object still registered.
        self._purge_destroyed()

    def overlapping(
        self, shape: RectangleShape, center: Vector2, layers: CollisionLayer, rotation_degrees: float = 0.0
    ) -> Tuple[GameObject, ...]:
        """Registered objects on any of ``layers`` whose colliders overlap ``shape`` placed at ``center``.

        A read-only spatial query: nothing moves and nobody is notified. It
        uses the same box pre-check and SAT test as ``step``, so "is this
        spot free?" (e.g. where to put a bonus) is answered by exactly the
        collision rules the simulation itself uses, not by a second,
        approximate collision system.
        """
        probe = shape.world_polygon(Vector2(center), rotation_degrees)
        probe_bounds = polygon_bounds(probe)
        found = []
        for game_object in self._objects:
            collider = game_object.get_component(ColliderComponent)
            if game_object.is_destroyed or not collider.enabled or not collider.layer & layers:
                continue
            if not probe_bounds.overlaps(collider.world_bounds()):
                continue
            if detect_polygon_collision(probe, collider.world_polygon()) is not None:
                found.append(game_object)
        return tuple(found)

    @property
    def objects(self) -> Tuple[GameObject, ...]:
        """Every object currently registered in the simulation."""
        return tuple(self._objects)

    def _purge_destroyed(self) -> None:
        self._objects = [game_object for game_object in self._objects if not game_object.is_destroyed]

    @staticmethod
    def _integrate(game_object: GameObject, dt: float) -> None:
        if not game_object.has_component(RigidBodyComponent):
            return
        body = game_object.get_component(RigidBodyComponent)
        transform = game_object.transform
        transform.rotate(body.angular_velocity * dt)
        transform.translate(body.velocity * dt)

    def _resolve_pairs(self, participants: List[GameObject]) -> List[Collision]:
        resolved: List[Collision] = []
        for first, second in combinations(participants, 2):
            first_collider = first.get_component(ColliderComponent)
            second_collider = second.get_component(ColliderComponent)
            if first_collider.is_static and second_collider.is_static:
                continue
            if not first_collider.interacts_with(second_collider):
                continue
            # Cheap box test first; the exact (SAT) test only for nearby pairs.
            if not first_collider.world_bounds().overlaps(second_collider.world_bounds()):
                continue
            contact = detect_polygon_collision(first_collider.world_polygon(), second_collider.world_polygon())
            if contact is None:
                continue
            if not (first_collider.is_trigger or second_collider.is_trigger):
                resolve_contact(first, second, contact, self._restitution)
            point = contact_point(first_collider.world_polygon(), second_collider.world_polygon())
            resolved.append(Collision(first, second, contact, point))
        return resolved

    @staticmethod
    def _notify(collisions: Tuple[Collision, ...]) -> None:
        for collision in collisions:
            first, second, contact = collision.first, collision.second, collision.contact
            # A handler may destroy its object (a shell that hit a tank). The
            # contact that caused it is still reported to both sides, but a
            # destroyed object takes part in no further contacts this step,
            # so one shell overlapping two tanks hits only one of them.
            if first.is_destroyed or second.is_destroyed:
                continue
            first.handle_collision(CollisionEvent(second, contact.normal, contact.depth, collision.point))
            second.handle_collision(CollisionEvent(first, -contact.normal, contact.depth, collision.point))

    def _resolve_bounds(self, participants: List[GameObject]) -> None:
        if self._bounds is None:
            return
        for game_object in participants:
            collider = game_object.get_component(ColliderComponent)
            if collider.is_static or not collider.collides_with_boundary():
                continue
            correction = self._bounds.correction_for(collider.world_bounds())
            if correction.length_squared() == 0:
                continue
            game_object.transform.translate(correction)
            # The correction points back into the world: that is the wall's
            # surface normal. Removing only the velocity against it lets
            # the body slide along the edge instead of stopping or bouncing.
            remove_velocity_into(game_object.get_component(RigidBodyComponent), Vector2(correction).normalize())
