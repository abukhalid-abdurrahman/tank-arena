"""What a player's tank looks like from the outside: the read model the HUD draws.

The HUD must show health, ammunition and active bonuses, but must never be
able to change them, and should not depend on how a tank is built. So it
does not get the tank. It gets a ``PlayerStatus``: a frozen snapshot of
plain values, read from the tank's components here, in the battle layer,
which is allowed to know about tanks.

Taking a snapshot every frame costs a few attribute reads for two
players. It is much simpler than subscribing a HUD to health, ammunition
and status-effect changes and keeping copies in sync, and it can never
show a stale value.
"""

from dataclasses import dataclass
from typing import Optional, Tuple

from components.ammunition_component import AmmunitionComponent
from components.health_component import HealthComponent
from components.status_effects_component import StatusEffectsComponent
from game_objects.tank import Tank
from status.status_effect import StatusEffectTimer


@dataclass(frozen=True)
class PlayerStatus:
    """One player's tank, as plain read-only values.

    ``is_destroyed`` is True when the player has no tank in the battle
    (it was destroyed this round); everything else is then zero or empty.
    """

    player_id: int
    health: float
    max_health: float
    ammunition: int
    max_ammunition: int
    effects: Tuple[StatusEffectTimer, ...]
    is_destroyed: bool

    @property
    def health_fraction(self) -> float:
        return self.health / self.max_health if self.max_health > 0 else 0.0


def read_player_status(player_id: int, tank: Optional[Tank]) -> PlayerStatus:
    """Snapshot ``tank``'s health, ammunition and timed effects; a destroyed status when there is no tank."""
    if tank is None or tank.is_destroyed:
        return PlayerStatus(player_id, 0.0, 0.0, 0, 0, (), is_destroyed=True)
    health = tank.get_component(HealthComponent)
    ammunition = tank.get_component(AmmunitionComponent)
    return PlayerStatus(
        player_id=player_id,
        health=health.current,
        max_health=health.maximum,
        ammunition=ammunition.count,
        max_ammunition=ammunition.maximum,
        effects=tank.get_component(StatusEffectsComponent).timers(),
        is_destroyed=False,
    )
