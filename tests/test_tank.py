"""Tank composition, the tank factory and the Battle scene, using fake resources."""

import pygame
import pytest

from components.audio_component import AudioComponent
from components.sprite_component import SpriteComponent
from game_objects.tank import Tank
from game_objects.tank_factory import create_tank
from input_system.player_input import PlayerInput
from resources.asset_catalog import SpriteId
from scenes.battle_scene import BattleScene
from settings import BattleSettings, PlayerSettings, PositionSettings, TankSettings
from ui.colors import BLACK

SCREEN_SIZE = (1280, 720)
SPRITE_SIZE = (256, 256)


class FakeResources:
    """Hands out one Surface per sprite id and counts how often each was requested."""

    def __init__(self):
        self.images = {}
        self.requests = []

    def get_image(self, image_id):
        self.requests.append(image_id)
        if image_id not in self.images:
            image = pygame.Surface(SPRITE_SIZE, pygame.SRCALPHA)
            image.fill((255, 0, 0) if image_id is SpriteId.RED_TANK else (0, 0, 255))
            self.images[image_id] = image
        return self.images[image_id]

    def get_sound(self, sound_id):
        raise AssertionError("tanks play no sounds yet")


def player(player_id, sprite, x, y, direction):
    return PlayerSettings(
        player_id=player_id,
        tank_sprite=sprite,
        spawn_position=PositionSettings(x=x, y=y),
        initial_direction_degrees=direction,
    )


def test_tank_is_composed_of_transform_sprite_and_audio():
    sprite = pygame.Surface(SPRITE_SIZE)

    tank = Tank(player_id=7, sprite=sprite, sound_source=FakeResources(), position=(10, 20), direction_degrees=180, scale=0.5)

    assert tank.player_id == 7
    assert tuple(tank.transform.position) == (10, 20)
    assert tank.transform.rotation == 180
    assert tuple(tank.transform.scale) == (0.5, 0.5)
    assert tank.get_component(SpriteComponent).image is sprite
    assert tank.has_component(AudioComponent)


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

    tank = create_tank(settings, TankSettings(scale=0.35), resources)

    assert tank.player_id == settings.player_id
    assert tuple(tank.transform.position) == (settings.spawn_position.x, settings.spawn_position.y)
    assert tank.transform.rotation == settings.initial_direction_degrees
    assert tank.get_component(SpriteComponent).image is resources.images[settings.tank_sprite]


def test_tanks_with_the_same_sprite_share_one_image():
    resources = FakeResources()
    first = create_tank(player(1, SpriteId.BLUE_TANK, 0, 0, 0), TankSettings(), resources)
    second = create_tank(player(2, SpriteId.BLUE_TANK, 50, 50, 0), TankSettings(), resources)

    assert first.get_component(SpriteComponent).image is second.get_component(SpriteComponent).image


class FakeInputSystem:
    """Hands out one PlayerInput per player id, like the real InputSystem."""

    def __init__(self):
        self.players = {}

    def player(self, player_id):
        return self.players.setdefault(player_id, PlayerInput(player_id))


def entered_battle(settings=None):
    scene = BattleScene(FakeResources(), settings or BattleSettings(), FakeInputSystem())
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


def test_tanks_stay_stationary_while_battle_updates():
    scene = entered_battle()
    start = [(tuple(tank.transform.position), tank.transform.rotation) for tank in scene.tanks]

    for _ in range(120):
        assert scene.update(1 / 60) is None

    assert [(tuple(tank.transform.position), tank.transform.rotation) for tank in scene.tanks] == start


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
