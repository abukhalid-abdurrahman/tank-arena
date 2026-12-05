"""Builds Tank instances from configuration (Factory pattern)."""

from game_objects.tank import Tank
from resources.resource_manager import ResourceManager
from settings import PlayerSettings, TankSettings


def create_tank(player: PlayerSettings, tank: TankSettings, resources: ResourceManager) -> Tank:
    """Create the tank described by one player's settings.

    The factory is the only place that knows about the settings format and
    the ResourceManager. Tank itself receives plain values (a Surface, a
    position, an angle), so it can be built in tests without config files
    or assets. The sprite comes from the cache, so every tank sharing a
    sprite shares a single loaded image.
    """
    return Tank(
        player_id=player.player_id,
        sprite=resources.get_image(player.tank_sprite),
        sound_source=resources,
        position=(player.spawn_position.x, player.spawn_position.y),
        direction_degrees=player.initial_direction_degrees,
        scale=tank.scale,
    )
