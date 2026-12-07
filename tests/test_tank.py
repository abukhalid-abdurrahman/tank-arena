"""Tank composition, the tank factory and the Battle scene, using fake resources."""

import dataclasses

import pygame
import pytest
from pygame.math import Vector2

from audio_fakes import make_mixer
from battle_fixtures import QUICK_ROUNDS, quick_battle_settings
from combat_fakes import FakeResources, RecordingLauncher, fake_frames
from input_fakes import FakeInputSystem
from components.ammunition_component import AmmunitionComponent
from components.animation_component import AnimationComponent
from components.audio_component import AudioComponent
from components.collider_component import ColliderComponent
from components.destructible_component import DestructibleComponent
from components.dust_component import DustComponent
from components.engine_sound_component import EngineSoundComponent
from components.health_bar_component import HealthBarComponent
from components.health_component import HealthComponent
from components.rigid_body_component import RigidBodyComponent
from components.shield_indicator_component import ShieldIndicatorComponent
from components.sprite_component import SpriteComponent
from components.status_effects_component import StatusEffectsComponent
from components.tank_movement_component import TankMovementComponent
from components.track_marks_component import TrackMarksComponent
from components.muzzle_flash_component import MuzzleFlashComponent
from components.team_component import TeamComponent
from components.weapon_component import WeaponComponent
from components.weapon_sound_component import WeaponSoundComponent
from effects.effect_factory import EffectFactory
from effects.ground_decals import GroundDecals
from game_objects.projectile import Projectile
from game_objects.tank_factory import TankFactory
from input_system.actions import InputAction
from input_system.player_input import PlayerInput
from physics.collision_layers import CollisionLayer
from resources.asset_catalog import MusicId, SpriteId
from arena.level_definition import SpawnPoint
from arena_fixtures import OPEN_LEVEL, make_level
from scenes.battle_scene import BattleScene
from settings import BattleSettings, CombatEffectsSettings, PlayerSettings, TankSettings, UiSettings
from ui.colors import BLACK

SCREEN_SIZE = (1280, 720)


def player(player_id, sprite):
    return PlayerSettings(player_id=player_id, tank_sprite=sprite)


def create_tank(factory, player_id, sprite, x, y, direction, player_input=None):
    return factory.create(player(player_id, sprite), player_input or PlayerInput(player_id), Vector2(x, y), direction)


def make_factory(resources=None, launcher=None):
    return TankFactory(
        TankSettings(),
        resources or FakeResources(),
        GroundDecals(SCREEN_SIZE),
        EffectFactory(CombatEffectsSettings(), fake_frames),
        launcher or RecordingLauncher(),
        make_mixer()[0],
    )


def test_tank_is_composed_of_physics_movement_combat_effects_and_presentation():
    tank = create_tank(make_factory(), 7, SpriteId.BLUE_TANK, 10, 20, 180)

    assert tank.player_id == 7
    for component_type in (
        RigidBodyComponent,
        ColliderComponent,
        TankMovementComponent,
        TrackMarksComponent,
        DustComponent,
        SpriteComponent,
        AudioComponent,
        EngineSoundComponent,
        HealthComponent,
        DestructibleComponent,
        TeamComponent,
        AmmunitionComponent,
        WeaponComponent,
        MuzzleFlashComponent,
        HealthBarComponent,
        WeaponSoundComponent,
        StatusEffectsComponent,
        ShieldIndicatorComponent,
    ):
        assert tank.has_component(component_type), component_type.__name__


@pytest.mark.parametrize(
    "player_id, sprite, position, direction",
    [(1, SpriteId.BLUE_TANK, (160, 360), 90), (2, SpriteId.RED_TANK, (1120, 360), 270)],
    ids=["player 1", "player 2"],
)
def test_factory_builds_tank_from_player_settings_at_the_given_spawn(player_id, sprite, position, direction):
    resources = FakeResources()

    tank = create_tank(make_factory(resources), player_id, sprite, *position, direction)

    assert tank.player_id == player_id
    assert tuple(tank.transform.position) == position
    assert tank.transform.rotation == direction
    assert tank.get_component(SpriteComponent).image is resources.images[sprite]


def test_tanks_with_the_same_sprite_share_one_image():
    factory = make_factory()
    first = create_tank(factory, 1, SpriteId.BLUE_TANK, 0, 0, 0)
    second = create_tank(factory, 2, SpriteId.BLUE_TANK, 50, 50, 0)

    assert first.get_component(SpriteComponent).image is second.get_component(SpriteComponent).image


def entered_battle(input_system=None, settings=None, level=OPEN_LEVEL):
    """A Battle scene whose first round's fight has just started (no start delay, no countdown)."""
    mixer, _ = make_mixer()
    scene = BattleScene(
        FakeResources(),
        settings or quick_battle_settings(),
        input_system or FakeInputSystem(),
        SCREEN_SIZE,
        mixer,
        level,
        UiSettings(),
        quit_game=lambda: None,
    )
    scene.on_enter()
    while not scene.match.is_combat_active:
        scene.update(1 / 60)
    return scene


def test_battle_creates_one_tank_per_configured_player():
    scene = entered_battle()

    assert [tank.player_id for tank in scene.battlefield.tanks] == [1, 2]
    assert all(tank in scene.battlefield.physics.objects for tank in scene.battlefield.tanks)
    assert [tuple(tank.transform.position) for tank in scene.battlefield.tanks] == [(160, 360), (1120, 360)]
    assert [tank.transform.rotation for tank in scene.battlefield.tanks] == [90, 270]


def test_player_one_uses_blue_tank_and_player_two_red_tank():
    scene = entered_battle()
    player_one, player_two = scene.battlefield.tanks

    assert player_one.get_component(SpriteComponent).image.get_at((128, 128))[:3] == (0, 0, 255)
    assert player_two.get_component(SpriteComponent).image.get_at((128, 128))[:3] == (255, 0, 0)


def test_tanks_stay_put_without_input():
    scene = entered_battle()
    start = [(tuple(tank.transform.position), tank.transform.rotation) for tank in scene.battlefield.tanks]

    for _ in range(120):
        assert scene.update(1 / 60) is None

    assert [(tuple(tank.transform.position), tank.transform.rotation) for tank in scene.battlefield.tanks] == start


def test_player_input_drives_only_that_players_tank():
    input_system = FakeInputSystem()
    scene = entered_battle(input_system)
    player_one, player_two = scene.battlefield.tanks
    # Player 1 faces right (90 degrees), so driving forward increases x.
    input_system.player(1).apply({InputAction.MOVE: 1.0})

    for _ in range(60):
        scene.update(1 / 60)

    assert player_one.transform.position.x > 160
    assert tuple(player_two.transform.position) == (1120, 360)


def test_battle_renders_both_tanks_on_the_arena_floor():
    scene = entered_battle()
    surface = pygame.Surface(SCREEN_SIZE)

    scene.render(surface)

    # Smoothscale resamples pixels, so compare the dominant channel, not exact values.
    blue_tank_pixel = surface.get_at((160, 360))
    red_tank_pixel = surface.get_at((1120, 360))
    floor_pixel = surface.get_at((640, 560))  # off-center: "FIGHT!" is shown in the middle at first
    assert blue_tank_pixel.b > max(blue_tank_pixel.r, blue_tank_pixel.g)
    assert red_tank_pixel.r > max(red_tank_pixel.g, red_tank_pixel.b)
    assert floor_pixel.g > max(floor_pixel.r, floor_pixel.b)


def test_window_area_outside_a_smaller_arena_stays_black():
    small_level = make_level(["." * 16] * 9, spawns=(SpawnPoint(1, 3, 4.5, 90), SpawnPoint(2, 13, 4.5, 270)))
    scene = entered_battle(level=small_level)
    surface = pygame.Surface(SCREEN_SIZE)

    scene.render(surface)

    assert surface.get_at((1000, 600))[:3] == BLACK
    assert surface.get_at((320, 180)).g > 0


def test_leaving_battle_destroys_its_tanks():
    scene = entered_battle()
    tanks = scene.battlefield.tanks

    scene.on_exit()

    assert scene.battlefield.tanks == () and len(scene.battlefield.game_objects) == 0
    assert all(tank.is_destroyed for tank in tanks)


def test_tank_is_its_players_team_and_can_be_hit_by_projectiles():
    tank = create_tank(make_factory(), 2, SpriteId.RED_TANK, 0, 0, 0)

    assert tank.get_component(TeamComponent).team_id == 2
    assert CollisionLayer.PROJECTILE in tank.get_component(ColliderComponent).mask


def test_shoot_input_fires_through_the_factorys_launcher():
    launcher = RecordingLauncher()
    player_input = PlayerInput(1)
    tank = create_tank(make_factory(launcher=launcher), 1, SpriteId.BLUE_TANK, 100, 100, 90, player_input)
    player_input.apply({InputAction.SHOOT: 1.0})

    tank.fixed_update(1 / 120)

    (request,) = launcher.requests
    assert request.owner is tank
    assert request.direction_degrees == 90


def projectiles_in(scene):
    return [game_object for game_object in scene.battlefield.game_objects if isinstance(game_object, Projectile)]


def test_battle_projectiles_join_the_scene_and_physics_and_hit_the_enemy():
    input_system = FakeInputSystem()
    scene = entered_battle(input_system)
    player_one, player_two = scene.battlefield.tanks
    input_system.player(1).apply({InputAction.SHOOT: 1.0})

    scene.update(1 / 60)
    (shell,) = projectiles_in(scene)
    assert shell in scene.battlefield.physics.objects and shell.owner is player_one

    input_system.player(1).apply({InputAction.SHOOT: 0.0})
    for _ in range(150):
        scene.update(1 / 60)

    health = player_two.get_component(HealthComponent)
    assert health.current == health.maximum - TankSettings().weapon.projectile.damage
    assert projectiles_in(scene) == []
    assert shell not in scene.battlefield.physics.objects


def test_battle_plays_the_background_music():
    assert BattleScene.music is MusicId.BACKGROUND


def test_a_tank_without_health_explodes_and_leaves_the_battle_but_its_explosion_stays():
    weak_tanks = dataclasses.replace(BattleSettings().tank, max_health=TankSettings().weapon.projectile.damage)
    input_system = FakeInputSystem()
    # A long result keeps the next round (and its fresh tanks) away while the explosion plays out.
    long_result = dataclasses.replace(QUICK_ROUNDS, result_duration=60.0)
    scene = entered_battle(input_system, quick_battle_settings(tank=weak_tanks, rounds=long_result))
    player_one, player_two = scene.battlefield.tanks
    input_system.player(1).apply({InputAction.SHOOT: 1.0})
    scene.update(1 / 60)
    input_system.player(1).apply({InputAction.SHOOT: 0.0})

    while not player_two.is_destroyed:
        scene.update(1 / 60)

    assert scene.battlefield.tanks == (player_one,)
    assert player_two not in scene.battlefield.physics.objects
    # The explosion is its own object at the wreck's last position, still playing after the tank is gone.
    wreck_position = player_two.transform.position
    explosions = [
        game_object
        for game_object in scene.battlefield.game_objects
        if game_object.has_component(AnimationComponent) and game_object.transform.position == wreck_position
    ]
    assert explosions

    for _ in range(300):
        scene.update(1 / 60)
    assert list(scene.battlefield.game_objects) == [player_one]


def test_locked_tank_ignores_its_player():
    launcher = RecordingLauncher()
    player_input = PlayerInput(1)
    tank = create_tank(make_factory(launcher=launcher), 1, SpriteId.BLUE_TANK, 100, 100, 90, player_input)
    player_input.apply({InputAction.SHOOT: 1.0, InputAction.MOVE: 1.0})

    tank.lock_controls()
    tank.fixed_update(1 / 120)

    assert launcher.requests == []
    assert tank.get_component(RigidBodyComponent).velocity.length() == 0


def test_an_unlocked_tank_obeys_its_player_again():
    launcher = RecordingLauncher()
    player_input = PlayerInput(1)
    tank = create_tank(make_factory(launcher=launcher), 1, SpriteId.BLUE_TANK, 100, 100, 90, player_input)
    player_input.apply({InputAction.SHOOT: 1.0, InputAction.MOVE: 1.0})
    tank.lock_controls()

    tank.unlock_controls()
    tank.fixed_update(1 / 120)

    assert len(launcher.requests) == 1
    assert tank.get_component(RigidBodyComponent).velocity.length() > 0


def test_cleared_ground_decals_are_fully_transparent_again():
    ground = GroundDecals((64, 64))
    stamp = pygame.Surface((16, 16), pygame.SRCALPHA)
    stamp.fill((90, 60, 30, 200))
    ground.stamp(stamp, Vector2(32, 32), 0)

    ground.clear()

    assert ground.surface.get_at((32, 32)).a == 0

