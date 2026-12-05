"""Plays the firing sound after each successful shot."""

from components.audio_component import AudioComponent
from components.component import Component
from components.weapon_component import Shot, WeaponComponent
from resources.asset_catalog import SoundId


class WeaponSoundComponent(Component):
    """Connects a WeaponComponent to an AudioComponent.

    The weapon only announces shots, and the AudioComponent only knows how
    to play sounds. This small adapter decides *which* sound a shot makes,
    so neither of them has to know about the other.
    """

    def __init__(self, weapon: WeaponComponent, audio: AudioComponent, sound_id: SoundId) -> None:
        super().__init__()
        self._weapon = weapon
        self._audio = audio
        self._sound_id = sound_id

    def on_attach(self) -> None:
        self._weapon.subscribe(self._on_shot)

    def on_destroy(self) -> None:
        self._weapon.unsubscribe(self._on_shot)

    def _on_shot(self, shot: Shot) -> None:
        self._audio.play(self._sound_id)
