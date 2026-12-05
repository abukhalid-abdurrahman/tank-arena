"""Shows a muzzle flash at the barrel after each successful shot."""

import pygame

from components.component import Component
from components.weapon_component import Shot, WeaponComponent
from effects.animation import AnimationClip, AnimationPlayer, draw_frame


class MuzzleFlashComponent(Component):
    """Listens to a WeaponComponent and plays the flash on every shot.

    The flash is drawn by this component, at the weapon's *current*
    muzzle, instead of being spawned as a separate object. So it sticks to
    the barrel while the tank keeps moving and turning during the
    fraction of a second it is visible.

    It reacts only to the weapon's ``Shot`` event, which is published only
    for successful shots. A shot rejected by cooldown or empty ammo
    produces no flash without this component checking anything.

    The weapon is passed in explicitly (dependency injection) rather than
    looked up, so the subscription exists from the moment the component is
    attached and not even the very first shot can be missed.
    """

    def __init__(self, weapon: WeaponComponent, clip: AnimationClip) -> None:
        super().__init__()
        self._weapon = weapon
        self._player = AnimationPlayer(clip)

    @property
    def is_visible(self) -> bool:
        return self._player.is_playing

    def on_attach(self) -> None:
        self._weapon.subscribe(self._on_shot)

    def update(self, delta_time: float) -> None:
        self._player.advance(delta_time)

    def render(self, surface: pygame.Surface) -> None:
        if not self._player.is_playing:
            return
        muzzle = self._weapon.muzzle
        draw_frame(surface, self._player.current_frame, muzzle.position, muzzle.direction_degrees, self._player.clip)

    def on_destroy(self) -> None:
        self._weapon.unsubscribe(self._on_shot)

    def _on_shot(self, shot: Shot) -> None:
        self._player.play()
