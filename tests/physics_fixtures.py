"""Builders for physics tests: generic bodies and static obstacles, no tanks or sprites involved."""

from pygame.math import Vector2

from components.collider_component import ColliderComponent
from components.rigid_body_component import RigidBodyComponent
from game_objects.game_object import GameObject
from physics.collision_layers import CollisionLayer
from physics.physics_system import PhysicsSystem
from physics.shapes import RectangleShape
from physics.world_bounds import WorldBounds

WORLD_SIZE = (400, 300)
EVERYTHING = (CollisionLayer.TANK, CollisionLayer.OBSTACLE, CollisionLayer.BOUNDARY)


def make_body(position, size=(20, 20), velocity=(0, 0), rotation=0.0, mass=1.0, layer=CollisionLayer.TANK, mask=EVERYTHING):
    """A dynamic box: it has a RigidBodyComponent."""
    body_object = GameObject(position=position, rotation=rotation)
    body = body_object.add_component(RigidBodyComponent(mass))
    body.velocity = Vector2(velocity)
    body_object.add_component(ColliderComponent(RectangleShape(*size), layer, mask))
    return body_object


def make_obstacle(position, size=(20, 20), rotation=0.0, layer=CollisionLayer.OBSTACLE, mask=EVERYTHING):
    """A static box (a wall or crate): a collider without a body, so physics never moves it."""
    obstacle = GameObject(position=position, rotation=rotation)
    obstacle.add_component(ColliderComponent(RectangleShape(*size), layer, mask))
    return obstacle


def make_physics(*objects, bounds=None, solver_iterations=4):
    physics = PhysicsSystem(solver_iterations=solver_iterations, restitution=0.0, bounds=bounds)
    for game_object in objects:
        physics.add(game_object)
    return physics


def world_bounds():
    return WorldBounds.from_size(WORLD_SIZE)


def velocity_of(game_object):
    return game_object.get_component(RigidBodyComponent).velocity


def collider_of(game_object):
    return game_object.get_component(ColliderComponent)
