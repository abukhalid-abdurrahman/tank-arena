"""Plays a one-shot animation at its owner's position, then removes the owner."""

import pygame

from components.component import Component
from effects.animation import AnimationClip, AnimationPlayer, draw_frame


class AnimationComponent(Component):
    """Turns a GameObject into a self-cleaning visual effect (explosion, smoke, sparks).

    The clip starts playing immediately. When it ends the owner is
    destroyed through the normal lifecycle, so finished effects never pile
    up in the scene.

    Animation is purely visual, so it advances in ``update`` with the
    real frame time, not in the fixed physics step.
    """

    def __init__(self, clip: AnimationClip, destroy_when_finished: bool = True) -> None:
        super().__init__()
        self._player = AnimationPlayer(clip, autoplay=True)
        self._destroy_when_finished = destroy_when_finished

    @property
    def player(self) -> AnimationPlayer:
        return self._player

    def update(self, delta_time: float) -> None:
        self._player.advance(delta_time)
        if not self._player.is_playing and self._destroy_when_finished:
            self.game_object.destroy()

    def render(self, surface: pygame.Surface) -> None:
        if not self._player.is_playing:
            return
        transform = self.game_object.transform
        draw_frame(surface, self._player.current_frame, transform.position, transform.rotation, self._player.clip)
