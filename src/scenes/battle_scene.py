"""Battle scene (Scene ID 1).

Current state: both players drive their tanks around an arena built from
a level file (walls, crates, oil barrels, rocks) and shoot at each other.
Tanks collide with each other, the scenery and the arena's edge; shells
damage the enemy tank and destructible obstacles, and a tank with no
health left explodes and is removed. Bonuses appear during the fight and are collected by driving
over them. The last tank standing wins the round (both destroyed in the
same frame: a draw), the result is shown, and the next round starts.
"""

import random
from typing import Callable, Dict, Optional, Tuple

import pygame
from pygame.math import Vector2

from arena.arena import Arena
from arena.level_definition import LevelDefinition
from audio.audio_mixer import AudioMixer
from bonuses.bonus_effects import BonusEffects
from bonuses.bonus_factory import BonusFactory
from bonuses.bonus_spawner import BonusSpawner
from components.collider_component import ColliderComponent
from components.destructible_component import Destroyed
from effects.effect_factory import EffectFactory
from effects.ground_decals import GroundDecals
from effects.combat_effects import CombatEffects
from game_objects.game_object import GameObject
from game_objects.game_object_collection import GameObjectCollection
from game_objects.projectile import Projectile
from game_objects.projectile_factory import ProjectileFactory
from game_objects.tank import Tank
from game_objects.tank_factory import TankFactory
from input_system.input_system import InputSystem
from physics.fixed_timestep import FixedTimestep
from physics.collision_layers import CollisionLayer, combine_layers
from physics.physics_system import PhysicsSystem
from physics.shapes import CollisionShape, RectangleShape
from physics.world_bounds import WorldBounds
from resources.asset_catalog import MusicId
from resources.resource_manager import ResourceManager
from rounds.round_lifecycle import RoundLifecycle, RoundPhase
from scenes.scene import Scene
from scenes.scene_id import SceneId
from settings import BattleSettings
from ui.colors import BLACK
from ui.round_result_banner import RoundResultBanner

# A new round is a fresh Battle scene: the SceneManager builds every scene
# from scratch, so nothing from the previous round can leak into the next.
NEXT_ROUND_SCENE = SceneId.BATTLE

# A new bonus needs a spot free of everything solid and of other bonuses.
BONUS_BLOCKING_LAYERS = combine_layers(
    (CollisionLayer.TANK, CollisionLayer.OBSTACLE, CollisionLayer.PROJECTILE, CollisionLayer.BONUS)
)


class BattleScene(Scene):
    """Spawns the tanks, wires the battle's systems together and runs each frame.

    Frame order (input was already read by the InputSystem in the game loop):

    1. **Fixed steps** (0..N per frame, from the FixedTimestep accumulator):
       game objects' ``fixed_update`` (movement sets velocities, weapons
       fire, projectiles age), then ``PhysicsSystem.step`` (integration,
       collisions, world edges, collision events -> hits and damage).
    2. **Frame update** with the real frame time: effects, animations, audio.
    3. **Round update**: the round is judged once per frame, after all the
       physics steps, and its phase may change (see ``RoundLifecycle``).
    4. **Render**: the arena floor, ground marks, the objects (by layer and
       depth, see ``game_objects.draw_order``), their overlays (health
       bars), then the result.

    The scene decides *what* exists and *when* each stage runs. Shooting,
    ammunition, projectile flight, collisions, damage and effects all live
    in components and systems. The scene only connects them:

    * the Arena (built from the level) creates walls and obstacles through
      ``_spawn``, sets the world's edge and says where each tank starts,
    * ``_spawn`` is the single way new objects (shells, explosions) enter
      the battle: into the object collection and, if solid, into physics,
    * projectile impacts and collected bonuses go to CombatEffects; a
      destroyed tank goes to CombatEffects (explosion) *and* to the round
      (elimination),
    * the BonusSpawner runs only while the round is FIGHTING; it creates
      bonuses through BonusFactory and ``_spawn``, and asks the
      PhysicsSystem whether a spot is free,
    * entering a round phase triggers the scene's reaction to it
      (``_phase_reactions``): ENDING locks the controls, ends bonus effects
      and removes shells and bonuses, RESULT shows and announces the
      outcome, FINISHED asks the SceneManager for a fresh Battle scene:
      the next round.

    One scene instance is one round. Restarting by rebuilding the scene,
    rather than resetting health, ammunition, cooldowns, positions, shells,
    effects and track marks one by one, means no reset step can be
    forgotten, and the old round's objects are destroyed (their sounds
    stopped, their subscriptions dropped) by the usual ``on_exit``.
    """

    music = MusicId.BACKGROUND

    def __init__(
        self,
        resources: ResourceManager,
        settings: BattleSettings,
        input_system: InputSystem,
        screen_size: Tuple[int, int],
        audio: AudioMixer,
        level: LevelDefinition,
        rng: Optional[random.Random] = None,
    ) -> None:
        self._resources = resources
        self._audio = audio
        self._settings = settings
        self._input_system = input_system
        self._level = level
        # The world is as big as the level, not the window: physics edges,
        # ground marks and bonus positions all use the arena's size.
        world_size = level.pixel_size
        physics = settings.physics
        self._ground = GroundDecals(world_size)
        self._physics = PhysicsSystem(
            solver_iterations=physics.solver_iterations,
            restitution=physics.restitution,
            bounds=WorldBounds.from_size(world_size),
        )
        self._fixed_timestep = FixedTimestep(step=1.0 / physics.update_rate_hz, max_substeps=physics.max_substeps)
        self._game_objects = GameObjectCollection()
        self._round = RoundLifecycle((player.player_id for player in settings.players), settings.rounds)
        self._world_size = world_size
        self._screen_size = screen_size
        self._rng = rng or random.Random()
        self._arena: Optional[Arena] = None
        self._bonus_spawner: Optional[BonusSpawner] = None
        # Built in on_enter, which is where a scene fetches its assets.
        self._combat_effects: Optional[CombatEffects] = None
        self._result_banner: Optional[RoundResultBanner] = None
        self._phase_reactions: Dict[RoundPhase, Callable[[], None]] = {
            RoundPhase.ENDING: self._end_combat,
            RoundPhase.RESULT: self._announce_result,
        }

    @property
    def tanks(self) -> Tuple[Tank, ...]:
        return tuple(game_object for game_object in self._game_objects if isinstance(game_object, Tank))

    @property
    def game_objects(self) -> GameObjectCollection:
        return self._game_objects

    @property
    def physics(self) -> PhysicsSystem:
        return self._physics

    @property
    def round(self) -> RoundLifecycle:
        return self._round

    @property
    def arena(self) -> Optional[Arena]:
        return self._arena

    def on_enter(self) -> None:
        countdown = self._settings.rounds.result_duration
        self._result_banner = RoundResultBanner(self._resources, self._screen_size, countdown)
        effects = EffectFactory(self._settings.effects, self._resources.get_animation_frames)
        self._combat_effects = combat_effects = CombatEffects(effects, self._settings.effects, self._spawn, self._audio)
        self._arena = arena = Arena(
            self._level,
            self._settings.arena,
            self._resources.get_image,
            on_obstacle_destroyed=combat_effects.on_obstacle_destroyed,
        )
        # Scenery first: tanks are then checked against walls and obstacles.
        arena.populate(self._spawn)
        projectiles = ProjectileFactory(self._resources, self._spawn, on_impact=combat_effects.on_impact)
        tanks = TankFactory(
            self._settings.tank,
            self._resources,
            self._ground,
            effects,
            projectiles,
            self._audio,
            on_destroyed=self._on_tank_destroyed,
        )
        tank_collider = self._settings.tank.collider
        tank_footprint = RectangleShape(tank_collider.width, tank_collider.height)
        for player in self._settings.players:
            pose = arena.require_free_spawn(player.player_id, self._physics, tank_footprint)
            player_input = self._input_system.player(player.player_id)
            self._spawn(tanks.create(player, player_input, pose.position, pose.direction_degrees))
        bonuses = BonusFactory(
            self._settings.bonuses,
            self._resources,
            BonusEffects(self._settings.bonuses),
            self._spawn,
            on_collected=combat_effects.on_bonus_collected,
        )
        self._bonus_spawner = BonusSpawner(
            self._settings.bonuses, self._world_size, bonuses.create, self._area_is_free, self._rng
        )

    @property
    def bonus_spawner(self) -> Optional[BonusSpawner]:
        return self._bonus_spawner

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
        if self._round.phase is RoundPhase.FIGHTING and self._bonus_spawner is not None:
            self._bonus_spawner.update(delta_time)

        entered_phase = self._round.update(delta_time)
        reaction = self._phase_reactions.get(entered_phase) if entered_phase is not None else None
        if reaction is not None:
            reaction()
        return NEXT_ROUND_SCENE if self._round.phase is RoundPhase.FINISHED else None

    def render(self, surface: pygame.Surface) -> None:
        surface.fill(BLACK)  # around the arena, if the window is larger than the level
        if self._arena is not None:
            self._arena.render_floor(surface)
        self._ground.render(surface)
        self._game_objects.render(surface)
        if self._round.phase is RoundPhase.RESULT and self._result_banner is not None:
            self._result_banner.render(surface, self._round.time_left_in_phase)

    def _on_tank_destroyed(self, destroyed: Destroyed) -> None:
        if self._combat_effects is not None:
            self._combat_effects.on_destroyed(destroyed)
        if isinstance(destroyed.game_object, Tank):
            self._round.eliminate(destroyed.game_object.player_id)

    def _end_combat(self) -> None:
        # The survivor keeps rolling to a stop and the wreck's explosion keeps
        # playing, but nobody can steer, shoot, deal damage or pick anything up.
        for tank in self.tanks:
            tank.lock_controls()
            tank.clear_status_effects()
        for game_object in self._game_objects:
            if isinstance(game_object, Projectile):
                game_object.destroy()
        if self._bonus_spawner is not None:
            self._bonus_spawner.remove_all()

    def _area_is_free(self, shape: CollisionShape, center: Vector2) -> bool:
        return not self._physics.overlapping(shape, center, BONUS_BLOCKING_LAYERS)

    def _announce_result(self) -> None:
        outcome = self._round.outcome
        if outcome is None or self._result_banner is None:
            return
        self._result_banner.show(outcome)
        rounds = self._settings.rounds
        self._audio.play(rounds.draw_sound if outcome.is_draw else rounds.victory_sound)

    def _spawn(self, game_object: GameObject) -> GameObject:
        self._game_objects.add(game_object)
        if game_object.has_component(ColliderComponent):
            self._physics.add(game_object)
        return game_object
