"""Stand-ins for bonus tests: a minimal bonus-collecting vehicle and a recording effects applier."""

from components.ammunition_component import AmmunitionComponent
from components.collider_component import ColliderComponent
from components.health_component import HealthComponent
from components.rigid_body_component import RigidBodyComponent
from components.status_effects_component import StatusEffectsComponent
from game_objects.game_object import GameObject
from physics.collision_layers import CollisionLayer
from physics.shapes import RectangleShape

COLLECTOR_MASK = (CollisionLayer.TANK, CollisionLayer.BONUS)


def make_collector(position=(0, 0), health=100.0, damage=0.0, ammunition=(30, 30), with_status=True):
    """A generic vehicle with the components bonuses work through. Not a Tank."""
    vehicle = GameObject(position=position)
    status = vehicle.add_component(StatusEffectsComponent()) if with_status else None
    vehicle.add_component(RigidBodyComponent(mass=1.0))
    vehicle.add_component(ColliderComponent(RectangleShape(40, 40), CollisionLayer.TANK, COLLECTOR_MASK))
    vehicle.add_component(HealthComponent(health, status)).take_damage(damage)
    maximum, initial = ammunition
    vehicle.add_component(AmmunitionComponent(maximum, initial))
    return vehicle


class RecordingEffects:
    """A BonusEffectApplier that accepts (or refuses) everyone and remembers who asked."""

    def __init__(self, accept=True):
        self.accept = accept
        self.calls = []

    def apply(self, bonus_type, collector):
        self.calls.append((bonus_type, collector))
        return self.accept
