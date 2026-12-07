"""PhysicsSystem with generic boxes: integration, collisions, sliding and world bounds."""

import pytest
from pygame.math import Vector2

from components.collider_component import ColliderComponent
from components.component import Component
from components.rigid_body_component import RigidBodyComponent
from game_objects.game_object import GameObject
from physics.collision_detection import detect_polygon_collision
from physics.collision_layers import CollisionLayer
from physics.shapes import RectangleShape
from physics_fixtures import (
    EVERYTHING,
    WORLD_SIZE,
    collider_of,
    make_body,
    make_obstacle,
    make_physics,
    velocity_of,
    world_bounds,
)

STEP = 1 / 120


def run(physics, steps, step=STEP):
    for _ in range(steps):
        physics.step(step)


def overlap_depth(first, second):
    contact = detect_polygon_collision(collider_of(first).world_polygon(), collider_of(second).world_polygon())
    return 0.0 if contact is None else contact.depth


def test_integration_moves_and_turns_dynamic_bodies():
    body = make_body((100, 100), velocity=(60, -30))
    body.get_component(RigidBodyComponent).angular_velocity = 90
    physics = make_physics(body)

    run(physics, 120)

    assert tuple(round(value, 6) for value in body.transform.position) == (160, 70)
    assert body.transform.rotation == pytest.approx(90)


def test_static_obstacle_never_moves():
    wall = make_obstacle((110, 100))
    physics = make_physics(make_body((100, 100), velocity=(200, 0)), wall)

    run(physics, 60)

    assert tuple(wall.transform.position) == (110, 100)


def test_body_cannot_pass_through_a_static_wall():
    body = make_body((50, 100), velocity=(300, 0))
    wall = make_obstacle((150, 100), size=(20, 200))
    physics = make_physics(body, wall)

    run(physics, 240)

    # Wall's left face is at x=140, body half-width 10: center stops at 130.
    assert body.transform.position.x == pytest.approx(130, abs=0.01)
    assert velocity_of(body).x == pytest.approx(0)


def test_head_on_bodies_stop_without_passing_through_or_gaining_speed():
    left = make_body((100, 100), velocity=(150, 0))
    right = make_body((200, 100), velocity=(-150, 0))
    physics = make_physics(left, right)

    run(physics, 120)

    assert left.transform.position.x < right.transform.position.x
    assert overlap_depth(left, right) == pytest.approx(0, abs=0.01)
    # With zero restitution the approach speed is absorbed, never amplified.
    assert velocity_of(left).length() + velocity_of(right).length() <= 300


def test_moving_body_pushes_a_resting_one():
    pusher = make_body((100, 100), velocity=(100, 0))
    resting = make_body((125, 100))
    physics = make_physics(pusher, resting)

    run(physics, 30)

    assert resting.transform.position.x > 125
    assert overlap_depth(pusher, resting) == pytest.approx(0, abs=0.01)


def test_collision_is_reported_for_the_step_it_happened():
    first, second = make_body((100, 100)), make_body((115, 100))
    physics = make_physics(first, second)

    physics.step(STEP)

    (collision,) = physics.collisions
    assert {collision.first, collision.second} == {first, second}
    assert collision.contact.depth == pytest.approx(5)


def test_deep_penetration_is_reduced_to_zero():
    first, second = make_body((100, 100)), make_body((102, 100))
    physics = make_physics(first, second)

    physics.step(STEP)

    assert overlap_depth(first, second) == pytest.approx(0, abs=0.01)


def test_body_slides_along_a_wall_it_hits_at_an_angle():
    # Driving down-right into a horizontal floor below.
    body = make_body((100, 100), velocity=(100, 100))
    floor = make_obstacle((200, 140), size=(400, 20))
    physics = make_physics(body, floor)

    run(physics, 120)

    assert body.transform.position.y == pytest.approx(120, abs=0.01)  # resting on the floor's top face (130 - 10)
    assert body.transform.position.x > 150  # kept moving sideways
    assert velocity_of(body).x == pytest.approx(100)
    assert velocity_of(body).y == pytest.approx(0)


@pytest.mark.parametrize(
    ("position", "velocity", "axis", "expected"),
    [
        pytest.param((20, 150), (-200, 0), 0, 10, id="left edge"),
        pytest.param((380, 150), (200, 0), 0, WORLD_SIZE[0] - 10, id="right edge"),
        pytest.param((200, 20), (0, -200), 1, 10, id="top edge"),
        pytest.param((200, 280), (0, 200), 1, WORLD_SIZE[1] - 10, id="bottom edge"),
    ],
)
def test_body_stops_at_each_world_edge_without_bouncing(position, velocity, axis, expected):
    body = make_body(position, velocity=velocity)
    physics = make_physics(body, bounds=world_bounds())

    run(physics, 60)

    assert body.transform.position[axis] == pytest.approx(expected)
    assert velocity_of(body)[axis] == 0


def test_rotated_collider_stays_fully_inside_the_world():
    body = make_body((15, 150), size=(20, 60), velocity=(-100, 0), rotation=90)
    physics = make_physics(body, bounds=world_bounds())

    run(physics, 60)

    # Rotated 90 degrees, the 60-long box spans 60 px horizontally.
    assert collider_of(body).world_bounds().left == pytest.approx(0)
    assert body.transform.position.x == pytest.approx(30)


def test_body_slides_along_the_world_edge():
    body = make_body((15, 150), velocity=(-100, 50))
    physics = make_physics(body, bounds=world_bounds())

    run(physics, 60)

    assert velocity_of(body) == Vector2(0, 50)
    assert body.transform.position.y > 150


def test_body_not_masked_against_boundary_may_leave_the_world():
    body = make_body((15, 150), velocity=(-100, 0), mask=(CollisionLayer.TANK,))
    physics = make_physics(body, bounds=world_bounds())

    run(physics, 60)

    assert body.transform.position.x < 0


def test_disabled_collider_still_moves_but_passes_through():
    ghost = make_body((50, 100), velocity=(300, 0))
    collider_of(ghost).enabled = False
    wall = make_obstacle((150, 100), size=(20, 200))
    physics = make_physics(ghost, wall)

    run(physics, 120)

    assert ghost.transform.position.x > 200


def test_layers_that_ignore_each_other_do_not_collide():
    tank = make_body((100, 100), velocity=(100, 0), mask=(CollisionLayer.TANK,))
    crate = make_obstacle((115, 100))
    physics = make_physics(tank, crate)

    physics.step(STEP)

    assert physics.collisions == ()


def test_destroyed_objects_leave_the_simulation():
    first, second = make_body((100, 100)), make_body((115, 100))
    physics = make_physics(first, second)
    second.destroy()

    physics.step(STEP)

    assert physics.collisions == ()
    assert tuple(first.transform.position) == (100, 100)


def test_inactive_objects_are_not_simulated():
    body = make_body((100, 100), velocity=(100, 0))
    physics = make_physics(body)
    body.set_active(False)

    run(physics, 10)

    assert tuple(body.transform.position) == (100, 100)


def test_adding_an_object_without_a_collider_fails_clearly():
    with pytest.raises(LookupError):
        make_physics(GameObject())


# --- Triggers and collision events ----------------------------------------------

class CollisionRecorder(Component):
    def __init__(self):
        super().__init__()
        self.events = []

    def on_collision(self, collision):
        self.events.append(collision)


# Bodies that should notice projectiles must list the PROJECTILE layer too (masks are mutual).
HITTABLE = EVERYTHING + (CollisionLayer.PROJECTILE,)


def with_recorder(game_object):
    return game_object.add_component(CollisionRecorder())


def make_trigger(position, velocity=(0, 0)):
    trigger = GameObject(position=position)
    trigger.add_component(RigidBodyComponent(1.0)).velocity = Vector2(velocity)
    trigger.add_component(
        ColliderComponent(RectangleShape(20, 20), CollisionLayer.PROJECTILE, EVERYTHING, is_trigger=True)
    )
    return trigger


def test_both_objects_hear_about_a_collision_with_opposite_normals():
    first, second = make_body((100, 100)), make_body((115, 100))
    first_events, second_events = with_recorder(first), with_recorder(second)

    make_physics(first, second).step(STEP)

    (first_event,), (second_event,) = first_events.events, second_events.events
    assert first_event.other is second and second_event.other is first
    assert tuple(first_event.normal) == (1, 0) and tuple(second_event.normal) == (-1, 0)
    assert first_event.point == second_event.point


def test_trigger_overlap_is_reported_but_nothing_is_pushed():
    trigger = make_trigger((110, 100))
    body = make_body((100, 100), mask=HITTABLE)
    events = with_recorder(body)

    make_physics(trigger, body).step(STEP)

    assert len(events.events) == 1
    assert tuple(body.transform.position) == (100, 100)
    assert tuple(trigger.transform.position) == (110, 100)


def test_contact_point_lies_where_the_shapes_overlap():
    small = make_trigger((119, 100))  # spans x 109..129
    big = make_body((90, 100), size=(40, 40), mask=HITTABLE)  # spans x 70..110
    events = with_recorder(small)

    make_physics(small, big).step(STEP)

    (event,) = events.events
    assert 109 <= event.point.x <= 110


class SelfDestructOnHit(Component):
    def on_collision(self, collision):
        self.game_object.destroy()


def test_object_destroyed_by_its_collision_leaves_physics_in_the_same_step():
    shell = make_trigger((100, 100))
    shell.add_component(SelfDestructOnHit())
    target = make_body((110, 100), mask=HITTABLE)
    physics = make_physics(shell, target)

    physics.step(STEP)

    assert shell.is_destroyed and shell not in physics.objects


# --- Static pickup triggers (bonuses) -------------------------------------------

PICKER = EVERYTHING + (CollisionLayer.BONUS,)


def make_pickup(position, mask=(CollisionLayer.TANK,)):
    """A static trigger on the BONUS layer, like a bonus lying in the arena."""
    pickup = GameObject(position=position)
    pickup.add_component(ColliderComponent(RectangleShape(20, 20), CollisionLayer.BONUS, mask, is_trigger=True))
    return pickup


def test_a_body_drives_straight_through_a_static_trigger_untouched():
    pickup = make_pickup((150, 100))
    body = make_body((100, 100), velocity=(120, 0), mask=PICKER)
    events = with_recorder(pickup)
    physics = make_physics(pickup, body)

    run(physics, 120)  # one second at 120 px/s: in, across and out of the trigger

    assert body.transform.position == Vector2(220, 100)
    assert velocity_of(body) == Vector2(120, 0)
    assert tuple(pickup.transform.position) == (150, 100)
    assert events.events  # the overlap was reported while it lasted


def test_an_overlap_is_reported_once_per_step_not_once_per_solver_iteration():
    pickup = make_pickup((100, 100))
    body = make_body((105, 100), mask=PICKER)
    events = with_recorder(pickup)
    physics = make_physics(pickup, body, solver_iterations=4)

    run(physics, 3)

    assert len(events.events) == 3


def test_a_trigger_ignores_bodies_whose_mask_lacks_its_layer():
    pickup = make_pickup((100, 100))
    body = make_body((105, 100), mask=EVERYTHING)  # tanks that cannot pick things up
    events = with_recorder(pickup)

    make_physics(pickup, body).step(STEP)

    assert events.events == []


# --- Overlap queries ---------------------------------------------------------------


def test_overlap_query_finds_colliders_on_the_requested_layers_only():
    wall = make_obstacle((100, 100))
    tank = make_body((200, 100))
    physics = make_physics(wall, tank)
    probe = RectangleShape(30, 30)

    assert physics.overlapping(probe, Vector2(110, 100), CollisionLayer.OBSTACLE) == (wall,)
    assert physics.overlapping(probe, Vector2(110, 100), CollisionLayer.TANK) == ()
    assert physics.overlapping(probe, Vector2(150, 100), CollisionLayer.OBSTACLE | CollisionLayer.TANK) == ()
    assert physics.overlapping(probe, Vector2(190, 100), CollisionLayer.OBSTACLE | CollisionLayer.TANK) == (tank,)


def test_overlap_query_uses_the_exact_rotated_shape():
    diamond = make_obstacle((100, 100), size=(40, 40), rotation=45)  # corners reach 28 px out along the axes
    physics = make_physics(diamond)
    probe = RectangleShape(4, 4)

    # Inside the diamond's bounding box, but outside the diamond itself.
    assert physics.overlapping(probe, Vector2(78, 78), CollisionLayer.OBSTACLE) == ()
    assert physics.overlapping(probe, Vector2(100, 76), CollisionLayer.OBSTACLE) == (diamond,)


def test_overlap_query_skips_disabled_and_destroyed_colliders_and_changes_nothing():
    disabled, destroyed = make_obstacle((100, 100)), make_obstacle((100, 100))
    collider_of(disabled).enabled = False
    physics = make_physics(disabled, destroyed)
    destroyed.destroy()

    assert physics.overlapping(RectangleShape(10, 10), Vector2(100, 100), CollisionLayer.OBSTACLE) == ()
    assert tuple(disabled.transform.position) == (100, 100)
