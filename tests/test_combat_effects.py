"""Combat feedback: muzzle flash, firing sound, impact and destruction effects."""

import pygame
import pytest
from pygame.math import Vector2

from audio_fakes import make_mixer
from combat.impact import ImpactKind, ProjectileImpact
from combat_fakes import RecordingLauncher, RecordingSpawn, fake_frames
from components.ammunition_component import AmmunitionComponent
from components.animation_component import AnimationComponent
from components.audio_component import AudioComponent
from components.destructible_component import Destroyed
from components.muzzle_flash_component import MuzzleFlashComponent
from components.weapon_component import WeaponComponent
from components.weapon_sound_component import WeaponSoundComponent
from effects.combat_effects import CombatEffects
from effects.effect_factory import EffectFactory
from effects.effect_id import EffectId
from game_objects.game_object import GameObject, RenderLayer
from input_system.player_input import PlayerInput
from resources.asset_catalog import SoundId
from settings import CombatEffectsSettings, EffectBurstSettings, EffectSettings, OffsetSettings, WeaponSettings

EFFECTS = CombatEffectsSettings()


def make_effect_factory(settings=EFFECTS):
    return EffectFactory(settings, fake_frames)


def sounds_played(backend):
    return [channel.sound for channel in backend.channels]


class ArmedObject:
    def __init__(self, ammunition=5):
        self.object = GameObject(position=(100, 100), rotation=90)
        self.object.add_component(AmmunitionComponent(maximum=5, initial=ammunition))
        self.weapon = self.object.add_component(
            WeaponComponent(PlayerInput(1), WeaponSettings(cooldown=1.0), RecordingLauncher())
        )
        self.flash = self.object.add_component(
            MuzzleFlashComponent(self.weapon, make_effect_factory().clip(EffectId.MUZZLE_FLASH))
        )
        mixer, self.audio_backend = make_mixer()
        audio = self.object.add_component(AudioComponent(mixer))
        self.object.add_component(WeaponSoundComponent(self.weapon, audio, SoundId.TANK_SHOOTING))


def test_muzzle_flash_and_sound_follow_a_successful_shot():
    armed = ArmedObject()

    armed.weapon.try_fire()

    assert armed.flash.is_visible
    assert sounds_played(armed.audio_backend) == [SoundId.TANK_SHOOTING]


def test_no_flash_or_sound_when_the_shot_is_rejected_by_cooldown():
    armed = ArmedObject()
    armed.weapon.try_fire()
    armed.object.update(1.0)  # flash finished, cooldown still running
    assert not armed.flash.is_visible

    armed.weapon.try_fire()

    assert not armed.flash.is_visible
    assert sounds_played(armed.audio_backend) == [SoundId.TANK_SHOOTING]


def test_no_flash_or_sound_when_out_of_ammunition():
    armed = ArmedObject(ammunition=0)

    armed.weapon.try_fire()

    assert not armed.flash.is_visible
    assert sounds_played(armed.audio_backend) == []


def test_muzzle_flash_is_drawn_at_the_muzzle():
    armed = ArmedObject()
    armed.weapon.try_fire()
    surface = pygame.Surface((300, 300), pygame.SRCALPHA)

    armed.object.render(surface)

    # Facing right: the flash starts at the muzzle and grows to the right.
    muzzle_x = round(armed.weapon.muzzle.position.x)
    assert surface.get_at((muzzle_x + 2, 100)).a > 0
    assert surface.get_at((muzzle_x - 3, 100)).a == 0


def test_muzzle_flash_follows_the_tank_while_visible():
    armed = ArmedObject()
    armed.weapon.try_fire()
    armed.object.transform.translate((0, 50))
    surface = pygame.Surface((300, 300), pygame.SRCALPHA)

    armed.object.render(surface)

    muzzle = armed.weapon.muzzle.position
    assert surface.get_at((round(muzzle.x) + 2, round(muzzle.y))).a > 0
    assert surface.get_at((round(muzzle.x) + 2, 100)).a == 0


def test_flash_goes_away_after_its_animation():
    armed = ArmedObject()
    armed.weapon.try_fire()

    armed.object.update(make_effect_factory().clip(EffectId.MUZZLE_FLASH).duration)

    assert not armed.flash.is_visible


def test_effect_factory_places_effects_with_their_configured_offset():
    settings = CombatEffectsSettings(smoke=EffectSettings(EFFECTS.smoke.sheet, offset=OffsetSettings(3, -6)))

    smoke = make_effect_factory(settings).create(EffectId.SMOKE, Vector2(50, 50))

    assert tuple(smoke.transform.position) == (53, 44)
    assert smoke.has_component(AnimationComponent)


def test_effect_factory_prepares_each_clip_once():
    requested = []

    def counting_frames(sheet_id):
        requested.append(sheet_id)
        return fake_frames(sheet_id)

    factory = EffectFactory(EFFECTS, counting_frames)
    for _ in range(5):
        factory.create(EffectId.EXPLOSION, Vector2())

    assert len(requested) == len(EffectId)


class CombatEffectsRig:
    def __init__(self, settings=EFFECTS):
        self.spawn = RecordingSpawn()
        mixer, self.audio_backend = make_mixer()
        self.factory = make_effect_factory(settings)
        self.effects = CombatEffects(self.factory, settings, self.spawn, mixer)

    def assert_burst(self, burst, position):
        assert len(self.spawn.spawned) == len(burst.effects)
        for effect, effect_id in zip(self.spawn.spawned, burst.effects):
            assert effect.get_component(AnimationComponent).player.clip is self.factory.clip(effect_id)
            offset = EFFECTS.effect(effect_id).offset
            assert tuple(effect.transform.position) == (position[0] + offset.x, position[1] + offset.y)
        assert sounds_played(self.audio_backend) == [burst.sound]


def impact(kind, position=(200, 120)):
    return ProjectileImpact(position=Vector2(position), kind=kind, target=GameObject(), damage_dealt=0.0)


@pytest.mark.parametrize(
    ("kind", "burst"),
    [(ImpactKind.TARGET, EFFECTS.target_hit), (ImpactKind.OBSTACLE, EFFECTS.obstacle_hit)],
    ids=["damaging hit", "obstacle hit"],
)
def test_impact_spawns_its_effects_at_the_contact_point_and_plays_its_sound(kind, burst):
    rig = CombatEffectsRig()

    rig.effects.on_impact(impact(kind))

    rig.assert_burst(burst, (200, 120))


def test_destroyed_tank_explodes_where_it_was():
    rig = CombatEffectsRig()

    rig.effects.on_destroyed(Destroyed(GameObject(), Vector2(400, 300), source=None))

    rig.assert_burst(EFFECTS.tank_destroyed, (400, 300))


def test_destroyed_obstacle_gets_its_own_smaller_burst():
    rig = CombatEffectsRig()

    rig.effects.on_obstacle_destroyed(Destroyed(GameObject(), Vector2(140, 100), source=None))

    rig.assert_burst(EFFECTS.obstacle_destroyed, (140, 100))
    largest = max(EFFECTS.effect(effect_id).size for effect_id in EFFECTS.obstacle_destroyed.effects)
    assert largest < max(EFFECTS.effect(effect_id).size for effect_id in EFFECTS.tank_destroyed.effects)


def test_effects_are_drawn_on_the_effects_layer_above_the_world():
    effect = make_effect_factory().create(EffectId.EXPLOSION, Vector2())

    assert effect.render_layer is RenderLayer.EFFECTS


def test_effects_clean_themselves_up_after_their_animation():
    rig = CombatEffectsRig()
    rig.effects.on_destroyed(Destroyed(GameObject(), Vector2(), source=None))
    longest = max(effect.get_component(AnimationComponent).player.clip.duration for effect in rig.spawn.spawned)

    for effect in rig.spawn.spawned:
        effect.update(longest)

    assert all(effect.is_destroyed for effect in rig.spawn.spawned)


def test_custom_bursts_come_from_configuration():
    settings = CombatEffectsSettings(
        obstacle_hit=EffectBurstSettings(effects=(EffectId.EXPLOSION,), sound=SoundId.WALL_COLLISION)
    )
    rig = CombatEffectsRig(settings)

    rig.effects.on_impact(impact(ImpactKind.OBSTACLE))

    assert len(rig.spawn.spawned) == 1
    assert sounds_played(rig.audio_backend) == [SoundId.WALL_COLLISION]
