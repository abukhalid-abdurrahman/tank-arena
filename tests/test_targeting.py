import pytest

from combat.targeting import can_damage, team_of
from combat_fakes import make_target, make_wall
from components.team_component import TeamComponent
from game_objects.game_object import GameObject


def shooter(team=None):
    owner = GameObject()
    if team is not None:
        owner.add_component(TeamComponent(team))
    return owner


@pytest.mark.parametrize(
    ("shooter_team", "target_team", "expected"),
    [
        pytest.param(1, 2, True, id="enemy team"),
        pytest.param(1, 1, False, id="same team"),
        pytest.param(None, 1, True, id="shooter without team"),
        pytest.param(1, None, True, id="target without team"),
    ],
)
def test_team_rules(shooter_team, target_team, expected):
    owner = shooter(shooter_team)

    assert can_damage(owner, team_of(owner), make_target((0, 0), team=target_team)) is expected


def test_owner_is_never_damaged_by_its_own_projectile():
    owner = make_target((0, 0), team=1)

    assert not can_damage(owner, None, owner)


def test_objects_without_health_cannot_be_damaged():
    assert not can_damage(shooter(), None, make_wall((0, 0)))
