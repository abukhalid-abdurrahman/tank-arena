"""What each bonus does, and who may collect it."""

import pytest

from bonus_fakes import make_collector
from bonuses.bonus_effects import BonusEffects
from bonuses.bonus_type import BonusType
from components.ammunition_component import AmmunitionComponent
from components.health_component import HealthComponent
from components.status_effects_component import StatusEffectsComponent
from game_objects.game_object import GameObject
from settings import BonusSettings, HealthBonusSettings, ShieldBonusSettings, SpeedBonusSettings, WeaponBonusSettings
from status.status_effect import Stat, StatusEffectId

SETTINGS = BonusSettings(
    health=HealthBonusSettings(amount=40),
    speed=SpeedBonusSettings(multiplier=1.5, duration=6),
    shield=ShieldBonusSettings(duration=5),
    weapon=WeaponBonusSettings(ammunition=15),
)
EFFECTS = BonusEffects(SETTINGS)


@pytest.mark.parametrize(
    ("damage", "expected_health", "used_up"),
    [(50, 90, True), (20, 100, True), (0, 100, False)],
    ids=["restores the amount", "never above maximum", "full health leaves it lying"],
)
def test_health_bonus(damage, expected_health, used_up):
    collector = make_collector(damage=damage)

    assert EFFECTS.apply(BonusType.HEALTH, collector) is used_up
    assert collector.get_component(HealthComponent).current == expected_health


def test_health_bonus_cannot_revive():
    collector = make_collector(damage=100)

    assert EFFECTS.apply(BonusType.HEALTH, collector) is False
    assert collector.get_component(HealthComponent).current == 0


@pytest.mark.parametrize(
    ("initial", "expected_count", "used_up"),
    [(5, 20, True), (25, 30, True), (30, 30, False)],
    ids=["adds rounds", "never above maximum", "full supply leaves it lying"],
)
def test_weapon_bonus_refills_ammunition(initial, expected_count, used_up):
    collector = make_collector(ammunition=(30, initial))

    assert EFFECTS.apply(BonusType.WEAPON, collector) is used_up
    assert collector.get_component(AmmunitionComponent).count == expected_count


def test_speed_bonus_starts_a_timed_movement_speed_boost():
    collector = make_collector()

    assert EFFECTS.apply(BonusType.SPEED, collector)

    status = collector.get_component(StatusEffectsComponent)
    assert status.multiplier(Stat.MOVEMENT_SPEED) == 1.5
    assert status.remaining(StatusEffectId.SPEED_BOOST) == 6


def test_shield_bonus_blocks_damage_until_it_expires():
    collector = make_collector()
    health = collector.get_component(HealthComponent)
    EFFECTS.apply(BonusType.SHIELD, collector)

    health.take_damage(30)
    assert health.current == 100

    for _ in range(5 * 120):
        collector.fixed_update(1 / 120)
    health.take_damage(30)
    assert health.current == 70


@pytest.mark.parametrize("bonus_type", [BonusType.SPEED, BonusType.SHIELD], ids=lambda bonus: bonus.name)
def test_collecting_a_timed_bonus_again_refreshes_its_duration(bonus_type):
    collector = make_collector()
    status = collector.get_component(StatusEffectsComponent)
    EFFECTS.apply(bonus_type, collector)
    for _ in range(240):
        collector.fixed_update(1 / 120)

    assert EFFECTS.apply(bonus_type, collector)

    effect_id = StatusEffectId.SPEED_BOOST if bonus_type is BonusType.SPEED else StatusEffectId.SHIELD
    assert status.remaining(effect_id) == pytest.approx(getattr(SETTINGS, bonus_type.name.lower()).duration)


@pytest.mark.parametrize("bonus_type", list(BonusType), ids=lambda bonus: bonus.name)
def test_objects_that_cannot_carry_status_effects_cannot_collect(bonus_type):
    wall_like = make_collector(damage=50, ammunition=(30, 0), with_status=False)

    assert EFFECTS.apply(bonus_type, wall_like) is False


@pytest.mark.parametrize("bonus_type", list(BonusType), ids=lambda bonus: bonus.name)
def test_inactive_objects_cannot_collect(bonus_type):
    collector = make_collector(damage=50, ammunition=(30, 0))
    collector.set_active(False)

    assert EFFECTS.apply(bonus_type, collector) is False


def test_a_collector_without_health_ignores_the_health_bonus():
    collector = GameObject()
    collector.add_component(StatusEffectsComponent())

    assert EFFECTS.apply(BonusType.HEALTH, collector) is False
    assert EFFECTS.apply(BonusType.WEAPON, collector) is False
