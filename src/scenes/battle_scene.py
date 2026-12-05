"""Battle scene (Scene ID 1).

Current state: both players drive their tanks around an empty arena. The
tanks collide with each other and with the window edges, and leave track
marks, dust and engine sound. Combat arrives in a later step.
"""

from typing import Optional, Tuple

import pygame

from effects.ground_decals import GroundDecals
from game_objects.game_object_collection import GameObjectCollection
from game_objects.tank import Tank
from game_objects.tank_factory import TankFactory
from input_system.input_system import InputSystem
from physics.fixed_timestep import FixedTimestep
from physics.physics_system import PhysicsSystem
from physics.world_bounds import WorldBounds
from resources.resource_manager import ResourceManager
from scenes.scene import Scene
from scenes.scene_id import SceneId
from settings import BattleSettings
from ui.colors import BLACK


class BattleScene(Scene):
    """Spawns the tanks and orchestrates simulation, effects and drawing each frame.

    Frame order (input was already read by the InputSystem in the game loop):

    1. **Fixed steps** (0..N per frame, from the FixedTimestep accumulator):
       game objects' ``fixed_update`` (movement turns input into velocity),
       then ``PhysicsSystem.step`` (integration, collisions, world edges).
    2. **Frame update** with the real frame time: effects and audio react
       to the new positions and speeds.
    3. **Render**: ground marks first, then the objects on top.

    The scene decides *what* exists and *when* each stage runs. *How*
    tanks move, collide or make dust lives in components and the physics
    system. The world bounds come from the size the scene is given, never
    from a hard-coded window size.
    """

    def __init__(
        self,
        resources: ResourceManager,
        settings: BattleSettings,
        input_system: InputSystem,
        world_size: Tuple[int, int],
    ) -> None:
        self._resources = resources
        self._settings = settings
        self._input_system = input_system
        physics = settings.physics
        self._ground = GroundDecals(world_size)
        self._physics = PhysicsSystem(
            solver_iterations=physics.solver_iterations,
            restitution=physics.restitution,
            bounds=WorldBounds.from_size(world_size),
        )
        self._fixed_timestep = FixedTimestep(step=1.0 / physics.update_rate_hz, max_substeps=physics.max_substeps)
        self._game_objects = GameObjectCollection()

    @property
    def tanks(self) -> Tuple[Tank, ...]:
        return tuple(game_object for game_object in self._game_objects if isinstance(game_object, Tank))

    @property
    def physics(self) -> PhysicsSystem:
        return self._physics

    def on_enter(self) -> None:
        factory = TankFactory(self._settings.tank, self._resources, self._ground)
        for player in self._settings.players:
            tank = factory.create(player, self._input_system.player(player.player_id))
            self._game_objects.add(tank)
            self._physics.add(tank)

    def on_exit(self) -> None:
        # Destroying the tanks also stops their engine loops and drops them
        # from the physics system on its next step.
        self._game_objects.destroy_all()

    def update(self, delta_time: float) -> Optional[SceneId]:
        step = self._fixed_timestep.step
        for _ in range(self._fixed_timestep.advance(delta_time)):
            self._game_objects.fixed_update(step)
            self._physics.step(step)
        self._game_objects.update(delta_time)
        return None

    def render(self, surface: pygame.Surface) -> None:
        surface.fill(BLACK)
        self._ground.render(surface)
        self._game_objects.render(surface)
