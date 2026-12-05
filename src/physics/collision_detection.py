"""Collision detection between convex polygons using the Separating Axis Theorem (SAT).

Why SAT: two convex shapes do *not* overlap exactly when some axis
exists on which their projections (their "shadows") do not overlap. For
polygons it is enough to test the edge normals of both. SAT also gives
the response what it needs for free: the axis with the *smallest*
overlap is the collision normal, and that overlap is the penetration
depth, the shortest push that separates the shapes.

Everything here is pure math on Vector2 lists, deterministic and
unit-testable.
"""

from dataclasses import dataclass
from typing import Iterator, Optional, Sequence, Tuple

from pygame.math import Vector2

from physics.shapes import Polygon

ProjectionRange = Tuple[float, float]


@dataclass(frozen=True)
class Contact:
    """How two shapes overlap.

    ``normal`` is a unit vector pointing from the first shape toward the
    second. Moving the second shape by ``normal * depth`` (or the first by
    the opposite) separates them.
    """

    normal: Vector2
    depth: float


@dataclass(frozen=True)
class Bounds:
    """An axis-aligned bounding box (AABB)."""

    left: float
    top: float
    right: float
    bottom: float

    def overlaps(self, other: "Bounds") -> bool:
        overlaps_horizontally = self.left < other.right and other.left < self.right
        overlaps_vertically = self.top < other.bottom and other.top < self.bottom
        return overlaps_horizontally and overlaps_vertically


def polygon_bounds(polygon: Sequence[Vector2]) -> Bounds:
    xs = [point.x for point in polygon]
    ys = [point.y for point in polygon]
    return Bounds(left=min(xs), top=min(ys), right=max(xs), bottom=max(ys))


def polygon_center(polygon: Sequence[Vector2]) -> Vector2:
    return sum(polygon, Vector2()) / len(polygon)


def detect_polygon_collision(first: Polygon, second: Polygon) -> Optional[Contact]:
    """Return the Contact if the convex polygons overlap, otherwise None. Touching is not overlapping."""
    smallest_overlap = float("inf")
    best_axis: Optional[Vector2] = None

    for axis in _separating_axis_candidates(first, second):
        first_min, first_max = _project(first, axis)
        second_min, second_max = _project(second, axis)
        overlap = min(first_max, second_max) - max(first_min, second_min)
        if overlap <= 0:
            return None  # found a separating axis: no collision
        if overlap < smallest_overlap:
            smallest_overlap, best_axis = overlap, axis

    if best_axis is None:
        return None
    # Make the normal point from the first polygon toward the second.
    if (polygon_center(second) - polygon_center(first)).dot(best_axis) < 0:
        best_axis = -best_axis
    return Contact(normal=best_axis, depth=smallest_overlap)


def contact_point(first: Polygon, second: Polygon) -> Vector2:
    """Estimate where two overlapping convex polygons touch.

    SAT tells *how far* the shapes overlap, not *where*. A good, cheap
    estimate is the average of the corners of each shape that lie inside
    the other: a shell's nose inside a tank hull gives exactly the nose.
    When no corner is inside (edges crossing like an X), the midpoint
    between the two centers is used.
    """
    inside = [point for point in first if _contains(second, point)]
    inside += [point for point in second if _contains(first, point)]
    if inside:
        return sum(inside, Vector2()) / len(inside)
    return (polygon_center(first) + polygon_center(second)) / 2


def _contains(polygon: Polygon, point: Vector2) -> bool:
    """True if ``point`` is inside (or on the edge of) the convex ``polygon``.

    The point is inside when it lies on the same side of every edge; the
    sign of the 2D cross product tells which side.
    """
    sides = set()
    for index, start in enumerate(polygon):
        edge = polygon[(index + 1) % len(polygon)] - start
        cross = edge.cross(point - start)
        if cross:
            sides.add(cross > 0)
    return len(sides) <= 1


def _separating_axis_candidates(first: Polygon, second: Polygon) -> Iterator[Vector2]:
    """Unit normals of every edge of both polygons."""
    for polygon in (first, second):
        for index, start in enumerate(polygon):
            edge = polygon[(index + 1) % len(polygon)] - start
            if edge.length_squared() > 0:
                yield Vector2(-edge.y, edge.x).normalize()


def _project(polygon: Polygon, axis: Vector2) -> ProjectionRange:
    projections = [point.dot(axis) for point in polygon]
    return min(projections), max(projections)
