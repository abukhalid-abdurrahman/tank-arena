"""Muzzle flash, firing sound and impact effects react only to the events they should."""

import pygame
import pytest
from pygame.math import Vector2

from combat.impact import ImpactKind, ProjectileImpact
from combat_fakes import RecordingLauncher, RecordingSpawn, fake_frames
from components.ammunition_component import AmmunitionComponent
from components.animation_component import AnimationComponent
from components.audio_component import AudioComponent
from components.muzzle_flash_component import MuzzleFlashComponent
from components.weapon_component import WeaponComponent
from components.weapon_sound_component import WeaponSoundComponent
from effects.effect_factory import EffectFactory
from effects.effect_id import EffectId
from effects.impact_effects import ImpactEffects
from game_objects.game_object import GameObject
from input_system.player_input import PlayerInput
from resources.asset_catalog import SoundId
from settings import CombatEffectsSettings, EffectSettings, ImpactSettings, OffsetSettings, WeaponSettings

MIXER_PARAMETERS = (44100, -16, 2)
EFFECTS = CombatEffectsSettings()


class FakeSound:
    def __init__(self, log, sound_id):
        self.log, self.sound_id = log, sound_id

    def play(self, loops=0):
        self.log.append(self.sound_id)


class SoundLog:
    """A SoundSource that records which sounds were played."""

    def __init__(self):
        self.played = []

    def get_sound(self, sound_id):
        return FakeSound(self.played, sound_id)


@pytest.fixture
def mixer_available(monkeypatch):
    monkeypatch.setattr(pygame.mixer, "get_init", lambda: MIXER_PARAMETERS)


def make_effect_factory(settings=EFFECTS):
    return EffectFactory(settings, fake_frames)


class ArmedObject:
    def __init__(self, ammunition=5, sound_log=None):
        self.object = GameObject(position=(100, 100), rotation=90)
        self.object.add_component(AmmunitionComponent(maximum=5, initial=ammunition))
        self.weapon = self.object.add_component(
            WeaponComponent(PlayerInput(1), WeaponSettings(cooldown=1.0), RecordingLauncher())
        )
        self.flash = self.object.add_component(
            MuzzleFlashComponent(self.weapon, make_effect_factory().clip(EffectId.MUZZLE_FLASH))
        )
        self.sounds = sound_log or SoundLog()
        audio = self.object.add_component(AudioComponent(self.sounds))
        self.object.add_component(WeaponSoundComponent(self.weapon, audio, SoundId.TANK_SHOOTING))


def test_muzzle_flash_and_sound_follow_a_successful_shot(mixer_available):
    armed = ArmedObject()

    armed.weapon.try_fire()

    assert armed.flash.is_visible
    assert armed.sounds.played == [SoundId.TANK_SHOOTING]


def test_no_flash_or_sound_when_the_shot_is_rejected_by_cooldown(mixer_available):
    armed = ArmedObject()
    armed.weapon.try_fire()
    armed.object.update(1.0)  # flash finished, cooldown still running
    assert not armed.flash.is_visible

    armed.weapon.try_fire()

    assert not armed.flash.is_visible
    assert armed.sounds.played == [SoundId.TANK_SHOOTING]


def test_no_flash_or_sound_when_out_of_ammunition(mixer_available):
    armed = ArmedObject(ammunition=0)

    armed.weapon.try_fire()

    assert not armed.flash.is_visible
    assert armed.sounds.played == []


def test_muzzle_flash_is_drawn_at_the_muzzle():
    armed = ArmedObject()
    armed.weapon.try_fire()
    surface = pygame.Surface((300, 300), pygame.SRCALPHA)

    armed.object.render(surface)

    # Muzzle 38 px ahead of (100, 100) facing right; the flash grows right from there.
    muzzle_x = round(armed.weapon.muzzle.position.x)
    assert surface.get_at((muzzle_x + 2, 100)).a > 0
    assert surface.get_at((muzzle_x - 3, 100)).a == 0


def test_flash_goes_away_after_its_animation():
    armed = ArmedObject()
    armed.weapon.try_fire()

    armed.object.update(make_effect_factory().clip(EffectId.MUZZLE_FLASH).duration)

    assert not armed.flash.is_visible


def test_effect_factory_places_effects_with_their_configured_offset():
    settings = CombatEffectsSettings(smoke=EffectSettings(EFFECTS.smoke.sheet, offset=OffsetSettings(3, -6)))
    factory = make_effect_factory(settings)

    smoke = factory.create(EffectId.SMOKE, Vector2(50, 50))

    assert tuple(smoke.transform.position) == (53, 44)
    assert smoke.has_component(AnimationComponent)


def impact(kind, position=(200, 120)):
    return ProjectileImpact(position=Vector2(position), kind=kind, target=GameObject(), damage_dealt=0.0)


@pytest.mark.parametrize("kind", [ImpactKind.TARGET, ImpactKind.OBSTACLE])
def test_impact_spawns_the_configured_effects_at_the_impact_position(mixer_available, kind):
    spawn = RecordingSpawn()
    sounds = SoundLog()
    audio = GameObject().add_component(AudioComponent(sounds))
    settings = CombatEffectsSettings(
        target_hit=ImpactSettings(effects=(EffectId.EXPLOSION, EffectId.BULLET_IMPACT), sound=SoundId.EXPLOSION),
        obstacle_hit=ImpactSettings(effects=(EffectId.BULLET_IMPACT,), sound=SoundId.PROJECTILE_IMPACT),
    )
    expected = settings.target_hit if kind is ImpactKind.TARGET else settings.obstacle_hit
    factory = make_effect_factory(settings)
    handler = ImpactEffects(factory, settings, spawn, audio)

    handler(impact(kind))

    assert len(spawn.spawned) == len(expected.effects)
    for effect, effect_id in zip(spawn.spawned, expected.effects):
        assert effect.get_component(AnimationComponent).player.clip is factory.clip(effect_id)
        offset = settings.effect(effect_id).offset
        assert tuple(effect.transform.position) == (200 + offset.x, 120 + offset.y)
    assert sounds.played == [expected.sound]


def test_impact_effects_clean_themselves_up():
    spawn = RecordingSpawn()
    audio = GameObject().add_component(AudioComponent(SoundLog()))
    handler = ImpactEffects(make_effect_factory(), EFFECTS, spawn, audio)
    handler(impact(ImpactKind.TARGET))
    longest = max(effect.get_component(AnimationComponent).player.clip.duration for effect in spawn.spawned)

    for effect in spawn.spawned:
        effect.update(longest)

    assert all(effect.is_destroyed for effect in spawn.spawned)
