"""What a projectile does when it touches something."""

from typing import Callable, Optional

from combat.impact import ImpactKind, ProjectileImpact
from combat.targeting import can_damage, is_ignored, team_of
from components.component import Component
from components.health_component import HealthComponent
from components.rigid_body_component import RigidBodyComponent
from game_objects.game_object import GameObject
from physics.collision_event import CollisionEvent

ImpactListener = Callable[[ProjectileImpact], None]


class ProjectileComponent(Component):
    """Turns a physical contact into a hit: damage if allowed, then the projectile is spent.

    The PhysicsSystem detects the contact (the projectile's collider is a
    trigger, so nothing gets shoved) and calls ``on_collision``. Then:

    * the owner is ignored completely: the shell passes through the tank
      that fired it,
    * anything else stops the shell, whether it is an enemy tank, a wall or
      a teammate,
    * damage is applied only if ``can_damage`` allows it, through the
      target's HealthComponent, so the projectile has no tank-specific code,
    * the impact is reported to ``on_impact`` (effects and sounds listen
      there) and the projectile destroys itself.

    The team is taken from the owner when the projectile is created, so a
    shell keeps its side even if the tank that fired it is destroyed.
    """

    def __init__(self, owner: GameObject, damage: float, on_impact: Optional[ImpactListener] = None) -> None:
        super().__init__()
        self._owner = owner
        self._team = team_of(owner)
        self._damage = damage
        self._on_impact = on_impact

    @property
    def owner(self) -> GameObject:
        return self._owner

    @property
    def team(self) -> Optional[int]:
        return self._team

    @property
    def damage(self) -> float:
        return self._damage

    def on_collision(self, collision: CollisionEvent) -> None:
        target = collision.other
        if is_ignored(self._owner, target):
            return

        damage_dealt = 0.0
        if can_damage(self._owner, self._team, target):
            damage_dealt = target.get_component(HealthComponent).take_damage(self._damage, source=self._owner)

        kind = ImpactKind.TARGET if damage_dealt > 0 else ImpactKind.OBSTACLE
        projectile = self.game_object
        projectile.get_component(RigidBodyComponent).stop()
        projectile.destroy()
        if self._on_impact is not None:
            self._on_impact(ProjectileImpact(collision.point, kind, target, damage_dealt))
