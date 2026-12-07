"""Controlled stand-ins for combat tests: no window, assets or audio device needed."""

import pygame

from components.collider_component import ColliderComponent
from components.health_component import HealthComponent
from components.rigid_body_component import RigidBodyComponent
from components.team_component import TeamComponent
from game_objects.game_object import GameObject
from physics.collision_layers import CollisionLayer
from physics.shapes import RectangleShape
from resources.asset_catalog import SpriteId
from settings import ProjectileSettings

FRAME_SIZE = (8, 8)
FRAMES_PER_SHEET = 4
SPRITE_SIZE = (256, 256)
# Distinct colors make rendering tests readable: a red tank on green grass.
FAKE_IMAGE_COLORS = {SpriteId.RED_TANK: (255, 0, 0), SpriteId.GRASS: (0, 160, 0)}
DEFAULT_FAKE_COLOR = (0, 0, 255)
TANK_MASK = (CollisionLayer.TANK, CollisionLayer.OBSTACLE, CollisionLayer.BOUNDARY, CollisionLayer.PROJECTILE)


def fake_frames(sheet_id=None, count=FRAMES_PER_SHEET):
    """Opaque square frames, standing in for a sliced sprite sheet."""
    frames = []
    for _ in range(count):
        frame = pygame.Surface(FRAME_SIZE, pygame.SRCALPHA)
        frame.fill((255, 255, 255, 255))
        frames.append(frame)
    return tuple(frames)


class FakeResources:
    """Hands out one cached Surface per image id; there is no audio device in tests."""

    def __init__(self):
        self.images = {}
        self.image_requests = []

    def get_image(self, image_id):
        self.image_requests.append(image_id)
        if image_id not in self.images:
            image = pygame.Surface(SPRITE_SIZE, pygame.SRCALPHA)
            image.fill(FAKE_IMAGE_COLORS.get(image_id, DEFAULT_FAKE_COLOR))
            self.images[image_id] = image
        return self.images[image_id]

    def get_animation_frames(self, sheet_id):
        return fake_frames(sheet_id)

    def get_font(self, font_id, size):
        # pygame's built-in default font: no font file needed in tests.
        pygame.font.init()
        return pygame.font.Font(None, size)

    def get_sound(self, sound_id):
        raise AssertionError("no sound is played without a mixer")


class RecordingLauncher:
    """A ProjectileLauncher that only remembers what it was asked to launch."""

    def __init__(self):
        self.requests = []

    def launch(self, request):
        self.requests.append(request)


class RecordingSpawn:
    """Stands in for a scene's spawn function."""

    def __init__(self):
        self.spawned = []

    def __call__(self, game_object):
        self.spawned.append(game_object)
        return game_object


def make_target(position, health=100.0, team=None, size=(40, 40), dynamic=True):
    """A generic damageable box: health, collider and optionally a team. Not a Tank."""
    target = GameObject(position=position)
    if dynamic:
        target.add_component(RigidBodyComponent(mass=1.0))
    target.add_component(ColliderComponent(RectangleShape(*size), CollisionLayer.TANK, TANK_MASK))
    target.add_component(HealthComponent(health))
    if team is not None:
        target.add_component(TeamComponent(team))
    return target


def make_wall(position, size=(20, 200)):
    """A static obstacle without health."""
    wall = GameObject(position=position)
    wall.add_component(
        ColliderComponent(RectangleShape(*size), CollisionLayer.OBSTACLE, (CollisionLayer.TANK, CollisionLayer.PROJECTILE))
    )
    return wall


def projectile_settings(**overrides):
    return ProjectileSettings(**{"speed": 100.0, "damage": 25.0, "lifetime": 2.0, **overrides})


def shell_image():
    return pygame.Surface((4, 12), pygame.SRCALPHA)
