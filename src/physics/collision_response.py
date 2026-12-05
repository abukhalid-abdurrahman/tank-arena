"""Collision response: separate overlapping bodies and remove velocity that drives them together.

Arcade model (no friction, no spin, optional bounce):

1. **Position correction**: push the bodies apart along the contact
   normal by the penetration depth, split by inverse mass. A static
   body (inverse mass 0) never moves, so the dynamic one takes the full
   correction.
2. **Velocity correction**: if the bodies still move toward each other
   along the normal, apply an impulse that cancels that approach speed
   (and reverses ``restitution`` of it, for bounce).

Only the *normal* part of the velocity is touched. The part parallel to
the surface is kept, which is exactly what makes a tank **slide along a
wall** instead of sticking to it when it hits at an angle.
"""

from typing import Optional

from pygame.math import Vector2

from components.rigid_body_component import RigidBodyComponent
from game_objects.game_object import GameObject
from physics.collision_detection import Contact


def resolve_contact(first: GameObject, second: GameObject, contact: Contact, restitution: float) -> None:
    """Resolve a contact whose normal points from ``first`` toward ``second``."""
    first_body = _body_of(first)
    second_body = _body_of(second)
    first_inverse_mass = first_body.inverse_mass if first_body else 0.0
    second_inverse_mass = second_body.inverse_mass if second_body else 0.0
    total_inverse_mass = first_inverse_mass + second_inverse_mass
    if total_inverse_mass == 0:
        return  # two static objects: nothing can move

    correction = contact.normal * (contact.depth / total_inverse_mass)
    first.transform.translate(-correction * first_inverse_mass)
    second.transform.translate(correction * second_inverse_mass)

    first_velocity = first_body.velocity if first_body else Vector2()
    second_velocity = second_body.velocity if second_body else Vector2()
    approach_speed = (second_velocity - first_velocity).dot(contact.normal)
    if approach_speed >= 0:
        return  # already separating: leave velocities alone

    impulse = contact.normal * (-(1.0 + restitution) * approach_speed / total_inverse_mass)
    if first_body:
        first_body.velocity = first_body.velocity - impulse * first_inverse_mass
    if second_body:
        second_body.velocity = second_body.velocity + impulse * second_inverse_mass


def remove_velocity_into(body: RigidBodyComponent, outward_normal: Vector2) -> None:
    """Cancel only the part of ``body.velocity`` moving against ``outward_normal`` (slide along the surface)."""
    into_surface = body.velocity.dot(outward_normal)
    if into_surface < 0:
        body.velocity = body.velocity - outward_normal * into_surface


def _body_of(game_object: GameObject) -> Optional[RigidBodyComponent]:
    if game_object.has_component(RigidBodyComponent):
        return game_object.get_component(RigidBodyComponent)
    return None
