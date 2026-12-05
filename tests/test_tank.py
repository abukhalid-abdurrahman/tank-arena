"""Tank composition, the tank factory and the Battle scene, using fake resources."""

import pygame
import pytest

from components.audio_component import AudioComponent
from components.collider_component import ColliderComponent
from components.dust_component import DustComponent
from components.engine_sound_component import EngineSoundComponent
from components.rigid_body_component import RigidBodyComponent
from components.sprite_component import SpriteComponent
from components.tank_movement_component import TankMovementComponent
from components.track_marks_component import TrackMarksComponent
from effects.ground_decals import GroundDecals
from game_objects.tank_factory import TankFactory
from input_system.actions import InputAction
from input_system.player_input import PlayerInput
from resources.asset_catalog import AnimationSheetId, SpriteId
from scenes.battle_scene import BattleScene
from settings import BattleSettings, PlayerSettings, PositionSettings, TankSettings
from ui.colors import BLACK

SCREEN_SIZE = (1280, 720)
SPRITE_SIZE = (256, 256)
SMOKE_FRAME_WIDTH = 20
SMOKE_GAP = 10
SMOKE_FRAME_COUNT = 3


def make_smoke_sheet():
    """A sprite sheet with opaque frames separated by fully transparent columns."""
    stride = SMOKE_FRAME_WIDTH + SMOKE_GAP
    sheet = pygame.Surface((stride * SMOKE_FRAME_COUNT, SMOKE_FRAME_WIDTH), pygame.SRCALPHA)
    for index in range(SMOKE_FRAME_COUNT):
        sheet.fill((200, 200, 200, 255), pygame.Rect(index * stride, 0, SMOKE_FRAME_WIDTH, SMOKE_FRAME_WIDTH))
    return sheet


def make_image(image_id):
    if image_id is AnimationSheetId.SMOKE_CLOUD:
        return make_smoke_sheet()
    image = pygame.Surface(SPRITE_SIZE, pygame.SRCALPHA)
    image.fill((255, 0, 0) if image_id is SpriteId.RED_TANK else (0, 0, 255))
    return image


class FakeResources:
    """Hands out one cached Surface per image id; there is no audio device in tests."""

    def __init__(self):
        self.images = {}

    def get_image(self, image_id):
        if image_id not in self.images:
            self.images[image_id] = make_image(image_id)
        return self.images[image_id]

    def get_sound(self, sound_id):
        raise AssertionError("no sound is played without a mixer")


def player(player_id, sprite, x, y, direction):
    return PlayerSettings(
        player_id=player_id,
        tank_sprite=sprite,
        spawn_position=PositionSettings(x=x, y=y),
        initial_direction_degrees=direction,
    )


def make_factory(resources=None):
    return TankFactory(TankSettings(), resources or FakeResources(), GroundDecals(SCREEN_SIZE))


def test_tank_is_composed_of_physics_movement_effects_and_presentation():
    tank = make_factory().create(player(7, SpriteId.BLUE_TANK, 10, 20, 180), PlayerInput(7))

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
    ):
        assert tank.has_component(component_type), component_type.__name__


@pytest.mark.parametrize(
    "settings",
    [
        player(1, SpriteId.BLUE_TANK, 160, 360, 90),
        player(2, SpriteId.RED_TANK, 1120, 360, 270),
    ],
    ids=["player 1", "player 2"],
)
def test_factory_builds_tank_from_player_settings(settings):
    resources = FakeResources()

    tank = make_factory(resources).create(settings, PlayerInput(settings.player_id))

    assert tank.player_id == settings.player_id
    assert tuple(tank.transform.position) == (settings.spawn_position.x, settings.spawn_position.y)
    assert tank.transform.rotation == settings.initial_direction_degrees
    assert tank.get_component(SpriteComponent).image is resources.images[settings.tank_sprite]


def test_tanks_with_the_same_sprite_share_one_image():
    factory = make_factory()
    first = factory.create(player(1, SpriteId.BLUE_TANK, 0, 0, 0), PlayerInput(1))
    second = factory.create(player(2, SpriteId.BLUE_TANK, 50, 50, 0), PlayerInput(2))

    assert first.get_component(SpriteComponent).image is second.get_component(SpriteComponent).image


class FakeInputSystem:
    """Hands out one PlayerInput per player id, like the real InputSystem."""

    def __init__(self):
        self.players = {}

    def player(self, player_id):
        return self.players.setdefault(player_id, PlayerInput(player_id))


def entered_battle(input_system=None):
    scene = BattleScene(FakeResources(), BattleSettings(), input_system or FakeInputSystem(), SCREEN_SIZE)
    scene.on_enter()
    return scene


def test_battle_creates_one_tank_per_configured_player():
    scene = entered_battle()

    assert [tank.player_id for tank in scene.tanks] == [1, 2]
    assert [tuple(tank.transform.position) for tank in scene.tanks] == [(160, 360), (1120, 360)]
    assert [tank.transform.rotation for tank in scene.tanks] == [90, 270]


def test_player_one_uses_blue_tank_and_player_two_red_tank():
    scene = entered_battle()
    player_one, player_two = scene.tanks

    assert player_one.get_component(SpriteComponent).image.get_at((128, 128))[:3] == (0, 0, 255)
    assert player_two.get_component(SpriteComponent).image.get_at((128, 128))[:3] == (255, 0, 0)


def test_tanks_stay_put_without_input():
    scene = entered_battle()
    start = [(tuple(tank.transform.position), tank.transform.rotation) for tank in scene.tanks]

    for _ in range(120):
        assert scene.update(1 / 60) is None

    assert [(tuple(tank.transform.position), tank.transform.rotation) for tank in scene.tanks] == start


def test_player_input_drives_only_that_players_tank():
    input_system = FakeInputSystem()
    scene = entered_battle(input_system)
    player_one, player_two = scene.tanks
    # Player 1 faces right (90 degrees), so driving forward increases x.
    input_system.player(1).apply({InputAction.MOVE: 1.0})

    for _ in range(60):
        scene.update(1 / 60)

    assert player_one.transform.position.x > 160
    assert tuple(player_two.transform.position) == (1120, 360)


def test_battle_renders_both_tanks_on_black_background():
    scene = entered_battle()
    surface = pygame.Surface(SCREEN_SIZE)

    scene.render(surface)

    # Smoothscale resamples pixels, so compare the dominant channel, not exact values.
    blue_tank_pixel = surface.get_at((160, 360))
    red_tank_pixel = surface.get_at((1120, 360))
    assert blue_tank_pixel.b > blue_tank_pixel.r
    assert red_tank_pixel.r > red_tank_pixel.b
    assert surface.get_at((640, 360))[:3] == BLACK


def test_leaving_battle_destroys_its_tanks():
    scene = entered_battle()
    tanks = scene.tanks

    scene.on_exit()

    assert scene.tanks == ()
    assert all(tank.is_destroyed for tank in tanks)
