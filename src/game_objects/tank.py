"""The Tank entity."""

import pygame

from components.audio_component import AudioComponent, SoundSource
from components.sprite_component import SpriteComponent
from components.transform_component import VectorLike
from game_objects.game_object import GameObject


class Tank(GameObject):
    """A player's tank, built from components.

    Tank only *declares its composition* (transform, sprite, audio) and its
    identity (which player owns it). It has no movement, drawing or sound
    code of its own; each component does its own job. Future capabilities
    (movement, weapon, health) are added here as further components.

    Nothing in this class refers to a specific player. Player 1 and Player 2
    differ only in the values passed in, which come from configuration.
    """

    def __init__(
        self,
        player_id: int,
        sprite: pygame.Surface,
        sound_source: SoundSource,
        position: VectorLike,
        direction_degrees: float,
        scale: float,
    ) -> None:
        super().__init__(position=position, rotation=direction_degrees, scale=(scale, scale))
        self._player_id = player_id
        self.add_component(SpriteComponent(sprite))
        self.add_component(AudioComponent(sound_source))

    @property
    def player_id(self) -> int:
        return self._player_id
