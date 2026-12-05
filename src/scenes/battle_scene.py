"""Battle scene (Scene ID 1).

Current state: both players drive their tanks around an empty arena and
shoot at each other. Tanks collide with each other and the window edges;
shells damage the enemy tank, and a tank with no health left explodes and
is removed. Round management (who won, what comes next) arrives later.
"""

from typing import Optional, Tuple

import pygame

from audio.audio_mixer import AudioMixer
from components.collider_component import ColliderComponent
from effects.effect_factory import EffectFactory
from effects.ground_decals import GroundDecals
from effects.combat_effects import CombatEffects
from game_objects.game_object import GameObject
from game_objects.game_object_collection import GameObjectCollection
from game_objects.projectile_factory import ProjectileFactory
from game_objects.tank import Tank
from game_objects.tank_factory import TankFactory
from input_system.input_system import InputSystem
from physics.fixed_timestep import FixedTimestep
from physics.physics_system import PhysicsSystem
from physics.world_bounds import WorldBounds
from resources.asset_catalog import MusicId
from resources.resource_manager import ResourceManager
from scenes.scene import Scene
from scenes.scene_id import SceneId
from settings import BattleSettings
from ui.colors import BLACK


class BattleScene(Scene):
    """Spawns the tanks, wires the battle's systems together and runs each frame.

    Frame order (input was already read by the InputSystem in the game loop):

    1. **Fixed steps** (0..N per frame, from the FixedTimestep accumulator):
       game objects' ``fixed_update`` (movement sets velocities, weapons
       fire, projectiles age), then ``PhysicsSystem.step`` (integration,
       collisions, world edges, collision events -> hits and damage).
    2. **Frame update** with the real frame time: effects, animations, audio.
    3. **Render**: ground marks first, then the objects on top.

    The scene decides *what* exists and *when* each stage runs. Shooting,
    ammunition, projectile flight, collisions, damage and effects all live
    in components and systems. The scene only connects them:

    * ``_spawn`` is the single way new objects (shells, explosions) enter
      the battle: into the object collection and, if solid, into physics,
    * projectile impacts and destroyed tanks are reported to CombatEffects.
    """

    music = MusicId.BACKGROUND

    def __init__(
        self,
        resources: ResourceManager,
        settings: BattleSettings,
        input_system: InputSystem,
        world_size: Tuple[int, int],
        audio: AudioMixer,
    ) -> None:
        self._resources = resources
        self._audio = audio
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
    def game_objects(self) -> GameObjectCollection:
        return self._game_objects

    @property
    def physics(self) -> PhysicsSystem:
        return self._physics

    def on_enter(self) -> None:
        effects = EffectFactory(self._settings.effects, self._resources.get_animation_frames)
        combat_effects = CombatEffects(effects, self._settings.effects, self._spawn, self._audio)
        projectiles = ProjectileFactory(self._resources, self._spawn, on_impact=combat_effects.on_impact)
        tanks = TankFactory(
            self._settings.tank,
            self._resources,
            self._ground,
            effects,
            projectiles,
            self._audio,
            on_destroyed=combat_effects.on_destroyed,
        )
        for player in self._settings.players:
            self._spawn(tanks.create(player, self._input_system.player(player.player_id)))

    def on_exit(self) -> None:
        # Destroying the objects also stops their engine loops and drops them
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

    def _spawn(self, game_object: GameObject) -> GameObject:
        self._game_objects.add(game_object)
        if game_object.has_component(ColliderComponent):
            self._physics.add(game_object)
        return game_object
