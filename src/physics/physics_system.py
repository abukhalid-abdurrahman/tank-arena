"""The PhysicsSystem: moves dynamic bodies and keeps colliders from overlapping."""

from dataclasses import dataclass
from itertools import combinations
from typing import Dict, List, Optional, Tuple

from pygame.math import Vector2

from components.collider_component import ColliderComponent
from components.rigid_body_component import RigidBodyComponent
from game_objects.game_object import GameObject
from physics.collision_detection import Bounds, Contact, polygon_bounds
from physics.collision_event import CollisionEvent
from physics.collision_layers import CollisionLayer
from physics.collision_response import remove_velocity_into, resolve_contact
from physics.narrow_phase import detect_collision, estimate_contact_point
from physics.shapes import CollisionShape, PlacedShape
from physics.world_bounds import WorldBounds


@dataclass(frozen=True)
class CandidatePair:
    """Two colliders that may touch this step; a static one's box is computed once per step."""

    first: GameObject
    second: GameObject
    first_collider: ColliderComponent
    second_collider: ColliderComponent
    first_static_bounds: Optional[Bounds]
    second_static_bounds: Optional[Bounds]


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

    Candidate pairs are found all-against-all (O(n^2)) once per step, and
    static-static pairs are dropped right there (see ``_candidate_pairs``),
    so the solver passes only test moving objects against everything else.
    The box test then rejects distant pairs. With the arena's few dozen
    colliders a step costs well under a millisecond (measured; see the
    README). A spatial grid would only pay off with many more *moving*
    objects, so it is left out until measurements call for it.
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
        self.remove_destroyed()
        active_objects = [game_object for game_object in self._objects if game_object.is_active]

        # A disabled collider still moves, it just stops colliding (e.g. a ghost power-up).
        for game_object in active_objects:
            self._integrate(game_object, dt)

        participants = [
            game_object for game_object in active_objects if game_object.get_component(ColliderComponent).enabled
        ]

        # Which pairs *could* touch does not change during a step: filter once,
        # then let every solver pass work only on those.
        candidates = self._candidate_pairs(participants)
        collisions: List[Collision] = []
        for iteration in range(self._solver_iterations):
            resolved = self._resolve_pairs(candidates)
            if iteration == 0:
                collisions = resolved
            self._resolve_bounds(participants)
        self._collisions = tuple(collisions)
        self._notify(self._collisions)
        # Objects destroyed by a collision (a shell that hit) leave right away,
        # so nothing outside sees a dead object still registered.
        self.remove_destroyed()

    def overlapping(
        self, shape: CollisionShape, center: Vector2, layers: CollisionLayer, rotation_degrees: float = 0.0
    ) -> Tuple[GameObject, ...]:
        """Registered objects on any of ``layers`` whose colliders overlap ``shape`` placed at ``center``.

        A read-only spatial query: nothing moves and nobody is notified. It
        uses the same box pre-check and narrow-phase test as ``step``, so
        "is this spot free?" (where to put a bonus, whether a spawn point is
        clear) is answered by exactly the collision rules the simulation
        itself uses, pixel masks included, not by a second, approximate
        collision system.
        """
        probe = PlacedShape(shape, Vector2(center), rotation_degrees)
        probe_bounds = polygon_bounds(probe.polygon())
        found = []
        for game_object in self._objects:
            collider = game_object.get_component(ColliderComponent)
            if game_object.is_destroyed or not collider.enabled or not collider.layer & layers:
                continue
            if not probe_bounds.overlaps(collider.world_bounds()):
                continue
            if detect_collision(probe, collider.placed_shape()) is not None:
                found.append(game_object)
        return tuple(found)

    @property
    def objects(self) -> Tuple[GameObject, ...]:
        """Every object currently registered in the simulation."""
        return tuple(self._objects)

    def remove_destroyed(self) -> None:
        """Forget every destroyed object now (``step`` also does it first thing, every step)."""
        self._objects = [game_object for game_object in self._objects if not game_object.is_destroyed]

    @staticmethod
    def _integrate(game_object: GameObject, dt: float) -> None:
        if not game_object.has_component(RigidBodyComponent):
            return
        body = game_object.get_component(RigidBodyComponent)
        transform = game_object.transform
        transform.rotate(body.angular_velocity * dt)
        transform.translate(body.velocity * dt)

    @staticmethod
    def _candidate_pairs(participants: List[GameObject]) -> List[CandidatePair]:
        """Pairs worth testing this step, in registration order, with static boxes precomputed.

        An arena is mostly static scenery: dozens of walls and obstacles,
        two tanks, a few shells. All-against-all, 43 colliders make 903
        pairs, and a profile showed the game spending ~7 ms per step just
        *looking* at them (4 solver passes x 903 pairs, each re-reading
        components and rebuilding both boxes). Two rules cut that down:

        * static-static pairs (a wall and a crate) and pairs whose layers
          never interact are dropped here, once per step, instead of in
          every solver pass. What remains is "something moving against
          everything else": about 80 pairs.
        * a static collider cannot move during a step, so its box is built
          once here and reused by every pass.
        """
        colliders = [game_object.get_component(ColliderComponent) for game_object in participants]
        static_bounds = {
            index: collider.world_bounds() for index, collider in enumerate(colliders) if collider.is_static
        }
        return [
            CandidatePair(
                first, second, colliders[i], colliders[j], static_bounds.get(i), static_bounds.get(j)
            )
            for (i, first), (j, second) in combinations(enumerate(participants), 2)
            if not (i in static_bounds and j in static_bounds) and colliders[i].interacts_with(colliders[j])
        ]

    def _resolve_pairs(self, candidates: List[CandidatePair]) -> List[Collision]:
        resolved: List[Collision] = []
        # A moving object appears in one pair per static collider, so its box
        # is built once per pass and rebuilt only after a contact moves it.
        moving_bounds: Dict[GameObject, Bounds] = {}

        def bounds_of(game_object: GameObject, collider: ColliderComponent, static: Optional[Bounds]) -> Bounds:
            if static is not None:
                return static
            if game_object not in moving_bounds:
                moving_bounds[game_object] = collider.world_bounds()
            return moving_bounds[game_object]

        for pair in candidates:
            first, second = pair.first, pair.second
            first_collider, second_collider = pair.first_collider, pair.second_collider
            # Broad phase: a cheap box test. The exact test (SAT, or pixel
            # masks for irregular obstacles) runs only for nearby pairs.
            first_bounds = bounds_of(first, first_collider, pair.first_static_bounds)
            second_bounds = bounds_of(second, second_collider, pair.second_static_bounds)
            if not first_bounds.overlaps(second_bounds):
                continue
            first_shape, second_shape = first_collider.placed_shape(), second_collider.placed_shape()
            contact = detect_collision(first_shape, second_shape)
            if contact is None:
                continue
            # The contact point is estimated before the response moves anything.
            point = estimate_contact_point(first_shape, second_shape)
            if not (first_collider.is_trigger or second_collider.is_trigger):
                resolve_contact(first, second, contact, self._restitution)
                moving_bounds.pop(first, None)
                moving_bounds.pop(second, None)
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
