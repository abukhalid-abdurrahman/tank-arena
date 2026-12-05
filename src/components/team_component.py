"""Which side an object fights for."""

from components.component import Component


class TeamComponent(Component):
    """A team id used to decide who may damage whom.

    In the current two-player game each player is their own team, so team
    filtering and "not the owner" give the same result. The component is
    what makes team games (2 vs 2, players vs AI turrets) a configuration
    change rather than a rewrite of the damage rules.
    """

    def __init__(self, team_id: int) -> None:
        super().__init__()
        self.team_id = team_id
