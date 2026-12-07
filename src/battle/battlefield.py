"""The Battlefield: the arena and everything in it, for the whole match."""

import random
from typing import Callable, Dict, Optional, Tuple, Type, TypeVar

import pygame
from pygame.math import Vector2

from arena.arena import Arena, SpawnPose
from arena.level_definition import LevelDefinition
from audio.audio_mixer import AudioMixer
from battle.player_status import PlayerStatus, read_player_status
from bonuses.bonus_effects import BonusEffects
from bonuses.bonus_factory import BonusFactory
from bonuses.bonus_spawner import BonusSpawner
from components.collider_component import ColliderComponent
from components.destructible_component import Destroyed
from effects.combat_effects import CombatEffects
from effects.effect_factory import EffectFactory
from effects.ground_decals import GroundDecals
from game_objects.game_object import GameObject
from game_objects.game_object_collection import GameObjectCollection
from game_objects.projectile import Projectile
from game_objects.projectile_factory import ProjectileFactory
from game_objects.tank import Tank
from game_objects.tank_factory import TankFactory
from input_system.input_system import InputSystem
from physics.collision_layers import CollisionLayer, combine_layers
from physics.fixed_timestep import FixedTimestep
from physics.physics_system import PhysicsSystem
from physics.shapes import CollisionShape, RectangleShape
from physics.world_bounds import WorldBounds
from resources.resource_manager import ResourceManager
from settings import BattleSettings, PlayerSettings
from ui.colors import BLACK

PlayerEliminatedListener = Callable[[int], None]
GameObjectKind = TypeVar("GameObjectKind", bound=GameObject)

# A new bonus needs a spot free of everything solid and of other bonuses.
BONUS_BLOCKING_LAYERS = combine_layers(
    (CollisionLayer.TANK, CollisionLayer.OBSTACLE, CollisionLayer.PROJECTILE, CollisionLayer.BONUS)
)


class Battlefield:
    """Owns the world of a match and runs it each frame; resets it between rounds.

    It plays the ``RoundStage`` role for the rounds: a round says *when* to
    reset, start or stop combat, and the battlefield does it by asking
    each subsystem to do its own part. No rule about rounds or scores
    lives here, and no rule about how a tank or a bonus works either.

    Frame (``simulate``; input was already read by the InputSystem):

    1. **Fixed steps** (0..N per frame, from the FixedTimestep
       accumulator): objects' ``fixed_update`` (movement, weapons,
       projectile ageing), then ``PhysicsSystem.step`` (collisions,
       collision events -> hits, damage, destruction).
    2. **Frame update** with the real frame time: effects, animations,
       audio, and the bonus schedule while combat is on.

    Which of these run is decided by the battle's current game state (see
    ``scenes.battle_states``), not by flags in here: ``simulate`` runs
    everything, ``animate`` only the frame update, and a paused game calls
    neither.

    The arena (walls, rocks) is built once and kept for the whole match.
    Between rounds, ``prepare_round`` gives a clean slate:

    ===================  =========================================================
    what                 how it is reset
    ===================  =========================================================
    tanks                old ones destroyed, fresh ones built by the TankFactory
                         at the validated spawn poses, controls locked
    shells               destroyed
    bonuses              removed with their spawner; a new spawner (and a fresh
                         schedule) comes with the next ``start_combat``
    crates, barrels      the destroyed ones are restored by the Arena
    track marks          wiped from the GroundDecals
    explosions, smoke    left alone: they finish their animation and remove
                         themselves (they never affect gameplay)
    ===================  =========================================================

    Why rebuild the tanks rather than reset them field by field: a tank
    destroyed in the last round has already left the world (the normal
    death lifecycle), so it must be built anew anyway. Building the
    survivor anew too means one code path, and every component (health,
    ammunition, cooldown, velocity, status effects, engine sound) starts
    at its initial value by construction. A ``reset`` method per
    component would have to be remembered for every component added later.
    """

    def __init__(
        self,
        resources: ResourceManager,
        settings: BattleSettings,
        input_system: InputSystem,
        audio: AudioMixer,
        level: LevelDefinition,
        on_player_eliminated: Optional[PlayerEliminatedListener] = None,
        rng: Optional[random.Random] = None,
    ) -> None:
        self._settings = settings
        self._input_system = input_system
        self._on_player_eliminated = on_player_eliminated
        self._rng = rng or random.Random()
        # The world is as big as the level, not the window: physics edges,
        # ground marks and bonus positions all use the arena's size.
        self._world_size = level.pixel_size
        physics = settings.physics
        self._ground = GroundDecals(self._world_size)
        self._physics = PhysicsSystem(
            solver_iterations=physics.solver_iterations,
            restitution=physics.restitution,
            bounds=WorldBounds.from_size(self._world_size),
        )
        self._fixed_timestep = FixedTimestep(step=1.0 / physics.update_rate_hz, max_substeps=physics.max_substeps)
        self._game_objects = GameObjectCollection()

        effects = EffectFactory(settings.effects, resources.get_animation_frames)
        self._combat_effects = combat_effects = CombatEffects(effects, settings.effects, self.spawn, audio)
        self._arena = Arena(
            level, settings.arena, resources.get_image, on_obstacle_destroyed=combat_effects.on_obstacle_destroyed
        )
        # Scenery first: the tanks' spawn points are then checked against it.
        self._arena.populate(self.spawn)
        projectiles = ProjectileFactory(resources, self.spawn, on_impact=combat_effects.on_impact)
        self._tanks = TankFactory(
            settings.tank, resources, self._ground, effects, projectiles, audio, on_destroyed=self._on_destroyed
        )
        self._bonuses = BonusFactory(
            settings.bonuses,
            resources,
            BonusEffects(settings.bonuses),
            self.spawn,
            on_collected=combat_effects.on_bonus_collected,
        )
        # Exists only while combat is on: no flag can disagree with the round.
        self._bonus_spawner: Optional[BonusSpawner] = None
        self._spawn_poses = self._place_first_tanks()

    # --- What is in the world -------------------------------------------------------

    @property
    def tanks(self) -> Tuple[Tank, ...]:
        return self._live(Tank)

    @property
    def game_objects(self) -> GameObjectCollection:
        return self._game_objects

    @property
    def physics(self) -> PhysicsSystem:
        return self._physics

    @property
    def arena(self) -> Arena:
        return self._arena

    def player_statuses(self) -> Tuple[PlayerStatus, ...]:
        """Every player's tank as read-only values, in the configured player order (for the HUD)."""
        tanks = {tank.player_id: tank for tank in self.tanks}
        return tuple(
            read_player_status(player.player_id, tanks.get(player.player_id)) for player in self._settings.players
        )

    @property
    def bonus_spawner(self) -> Optional[BonusSpawner]:
        """The current round's bonus schedule; None while combat is off."""
        return self._bonus_spawner

    def spawn(self, game_object: GameObject) -> GameObject:
        """The single way objects enter the battle: into the collection and, if solid, into physics."""
        self._game_objects.add(game_object)
        if game_object.has_component(ColliderComponent):
            self._physics.add(game_object)
        return game_object

    # --- The frame ------------------------------------------------------------------

    def simulate(self, delta_time: float) -> None:
        """Run the whole world: movement, weapons, physics and collisions, then ``animate``, then bonuses."""
        step = self._fixed_timestep.step
        for _ in range(self._fixed_timestep.advance(delta_time)):
            self._game_objects.fixed_update(step)
            self._physics.step(step)
        self.animate(delta_time)
        if self._bonus_spawner is not None:
            self._bonus_spawner.update(delta_time)

    def animate(self, delta_time: float) -> None:
        """Only the frame update (animations, effects, sounds): nothing moves, fires or collides.

        Movement, shooting, projectile flight and collisions all live in
        ``fixed_update`` and the physics step, which this skips. A
        countdown uses it, so leftover smoke keeps drifting while the
        tanks stand still by construction, not because of a flag.
        """
        self._game_objects.update(delta_time)

    def render(self, surface: pygame.Surface) -> None:
        surface.fill(BLACK)  # around the arena, if the window is larger than the level
        self._arena.render_floor(surface)
        self._ground.render(surface)
        self._game_objects.render(surface)

    def destroy_all(self) -> None:
        """Destroy every object (stopping their sounds), e.g. when the scene is left."""
        self._bonus_spawner = None
        self._game_objects.destroy_all()

    # --- RoundStage: what a round asks of the world ---------------------------------

    def prepare_round(self) -> None:
        for game_object in (*self.tanks, *self._live(Projectile)):
            game_object.destroy()
        self._remove_bonuses()
        # The countdown runs no physics steps, which is where physics forgets
        # destroyed objects, so do it now: no stale tank, shell or crate is
        # left in the simulation while the new round counts down.
        self._physics.remove_destroyed()
        self._arena.restore_obstacles(self.spawn)
        self._ground.clear()
        for player in self._settings.players:
            self._place_tank(player, self._spawn_poses[player.player_id])

    def start_combat(self) -> None:
        for tank in self.tanks:
            tank.unlock_controls()
        self._bonus_spawner = BonusSpawner(
            self._settings.bonuses, self._world_size, self._bonuses.create, self._area_is_free, self._rng
        )

    def stop_combat(self) -> None:
        # The survivor keeps rolling to a stop and the wreck's explosion keeps
        # playing, but nobody can steer, shoot, deal damage or pick anything up.
        for tank in self.tanks:
            tank.lock_controls()
            tank.clear_status_effects()
        for shell in self._live(Projectile):
            shell.destroy()
        self._remove_bonuses()

    # --- Internals ------------------------------------------------------------------

    def _place_first_tanks(self) -> Dict[int, SpawnPose]:
        """Check every spawn point once (against the scenery and the tanks already placed) and place the tanks.

        The poses are remembered: the level and the scenery at the spawn
        points never change, so later rounds reuse them without checking again.
        """
        collider = self._settings.tank.collider
        footprint = RectangleShape(collider.width, collider.height)
        poses: Dict[int, SpawnPose] = {}
        for player in self._settings.players:
            poses[player.player_id] = self._arena.require_free_spawn(player.player_id, self._physics, footprint)
            self._place_tank(player, poses[player.player_id])
        return poses

    def _place_tank(self, player: PlayerSettings, pose: SpawnPose) -> None:
        player_input = self._input_system.player(player.player_id)
        tank = self._tanks.create(player, player_input, pose.position, pose.direction_degrees)
        # Every tank enters the world with its controls locked; only a round's
        # ``start_combat`` hands them to the player.
        tank.lock_controls()
        self.spawn(tank)

    def _remove_bonuses(self) -> None:
        if self._bonus_spawner is not None:
            self._bonus_spawner.remove_all()
        self._bonus_spawner = None

    def _live(self, kind: Type[GameObjectKind]) -> Tuple[GameObjectKind, ...]:
        return tuple(
            game_object
            for game_object in self._game_objects
            if isinstance(game_object, kind) and not game_object.is_destroyed
        )

    def _on_destroyed(self, destroyed: Destroyed) -> None:
        self._combat_effects.on_destroyed(destroyed)
        if isinstance(destroyed.game_object, Tank) and self._on_player_eliminated is not None:
            self._on_player_eliminated(destroyed.game_object.player_id)

    def _area_is_free(self, shape: CollisionShape, center: Vector2) -> bool:
        return not self._physics.overlapping(shape, center, BONUS_BLOCKING_LAYERS)
