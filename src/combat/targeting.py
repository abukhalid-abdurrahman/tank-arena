"""Damage eligibility: who a projectile may hurt.

Physical collision and permission to damage are separate questions. The
PhysicsSystem decides *whether two colliders touch* using layers and masks.
These rules decide *whether that touch hurts*. Keeping them apart means the
physics system never contains player- or team-specific rules.
"""

from typing import Optional

from components.health_component import HealthComponent
from components.team_component import TeamComponent
from game_objects.game_object import GameObject


def team_of(game_object: GameObject) -> Optional[int]:
    if game_object.has_component(TeamComponent):
        return game_object.get_component(TeamComponent).team_id
    return None


def is_ignored(owner: GameObject, target: GameObject) -> bool:
    """A projectile passes through the object that fired it (e.g. right at the muzzle)."""
    return target is owner


def can_damage(owner: GameObject, team: Optional[int], target: GameObject) -> bool:
    """True if a projectile fired by ``owner`` for ``team`` may damage ``target``."""
    if is_ignored(owner, target) or not target.has_component(HealthComponent):
        return False
    target_team = team_of(target)
    is_friendly = team is not None and target_team == team
    return not is_friendly
