"""Fires projectiles when its owner pulls the trigger."""

from dataclasses import dataclass
from typing import Callable, List, Optional

from pygame.math import Vector2

from combat.cooldown import Cooldown
from combat.launch import LaunchRequest, ProjectileLauncher
from combat.muzzle import MuzzlePose, muzzle_pose
from components.ammunition_component import AmmunitionComponent
from components.component import Component
from input_system.actions import InputAction
from input_system.player_input import PlayerInput
from settings import WeaponSettings


@dataclass(frozen=True)
class Shot:
    """Published after every successful shot (Observer pattern)."""

    muzzle: MuzzlePose


ShotListener = Callable[[Shot], None]


class WeaponComponent(Component):
    """Decides *when* a shot happens and *where* it comes from.

    Per physics step, while the Shoot action is held:

    1. the weapon must be enabled (``enabled``),
    2. there must be ammunition (sibling ``AmmunitionComponent``),
    3. the cooldown must have elapsed,
    4. then: compute the muzzle pose, ask the launcher for a projectile,
       consume one round, restart the cooldown and tell listeners.

    If any check fails nothing happens: no projectile, no ammo spent, no
    muzzle flash. Holding Shoot fires at the cooldown rate, not once per
    frame, because the cooldown is the only thing that lets a shot through.

    What the weapon deliberately does *not* do:

    * read keys or buttons (it asks ``PlayerInput`` for the logical action),
    * build, move or collide projectiles (``ProjectileLauncher`` + physics),
    * draw or play anything (``MuzzleFlashComponent`` and
      ``WeaponSoundComponent`` subscribe to its shots).

    It runs in ``fixed_update`` so fire rate and cooldown timing are exact
    and identical at any frame rate. ``try_fire`` is public so non-player
    shooters (a future AI turret) can fire without an input device.
    """

    def __init__(self, player_input: PlayerInput, settings: WeaponSettings, launcher: ProjectileLauncher) -> None:
        super().__init__()
        self._player_input = player_input
        self._settings = settings
        self._launcher = launcher
        self._cooldown = Cooldown(settings.cooldown)
        self._muzzle_offset = Vector2(settings.muzzle_offset.x, settings.muzzle_offset.y)
        self._listeners: List[ShotListener] = []
        self._ammunition: Optional[AmmunitionComponent] = None
        self.enabled = True

    @property
    def cooldown(self) -> Cooldown:
        return self._cooldown

    @property
    def muzzle(self) -> MuzzlePose:
        """Where a shot fired right now would start, and which way it would go."""
        return muzzle_pose(self.game_object.transform, self._muzzle_offset)

    def subscribe(self, listener: ShotListener) -> None:
        self._listeners.append(listener)

    def unsubscribe(self, listener: ShotListener) -> None:
        if listener in self._listeners:
            self._listeners.remove(listener)

    def fixed_update(self, step: float) -> None:
        self._cooldown.tick(step)
        if self._player_input.is_pressed(InputAction.SHOOT):
            self.try_fire()

    def can_fire(self) -> bool:
        return self.enabled and not self._require_ammunition().is_empty and self._cooldown.is_ready

    def try_fire(self) -> bool:
        """Fire one shot if allowed. Returns whether a shot was fired."""
        if not self.can_fire():
            return False
        muzzle = self.muzzle
        self._launcher.launch(
            LaunchRequest(
                position=muzzle.position,
                direction_degrees=muzzle.direction_degrees,
                owner=self.game_object,
                projectile=self._settings.projectile,
            )
        )
        self._require_ammunition().consume()
        self._cooldown.start()
        shot = Shot(muzzle)
        for listener in tuple(self._listeners):
            listener(shot)
        return True

    def on_destroy(self) -> None:
        self._listeners.clear()

    def _require_ammunition(self) -> AmmunitionComponent:
        # Looked up on first use, so components can be added in any order.
        if self._ammunition is None:
            self._ammunition = self.game_object.get_component(AmmunitionComponent)
        return self._ammunition
