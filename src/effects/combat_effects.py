"""Turns combat events into explosions, sparks, smoke and sound."""

from typing import Callable, Mapping

from pygame.math import Vector2

from audio.audio_mixer import AudioMixer
from combat.impact import ImpactKind, ProjectileImpact
from components.bonus_component import BonusCollected
from components.destructible_component import Destroyed
from effects.effect_factory import EffectFactory
from game_objects.game_object import GameObject
from settings import CombatEffectsSettings, EffectBurstSettings

SpawnFunction = Callable[[GameObject], None]


class CombatEffects:
    """Listener for battle events (Observer pattern): impacts, destroyed tanks and obstacles, collected bonuses.

    Gameplay code only reports *what happened* (``ProjectileImpact``,
    ``Destroyed``, ``BonusCollected``). This class decides what it looks and
    sounds like, from configuration: an "effect burst" is a list of animations to spawn plus
    one sound.

    Effects are spawned as their own short-lived GameObjects at the event's
    position, so they keep playing after the shell or tank that caused
    them is gone, and each removes itself when its animation ends.
    Impacts use the contact point estimated by the PhysicsSystem, so a shell
    striking the side of a tank explodes on the side.
    """

    def __init__(
        self,
        factory: EffectFactory,
        settings: CombatEffectsSettings,
        spawn: SpawnFunction,
        mixer: AudioMixer,
    ) -> None:
        self._factory = factory
        self._settings = settings
        self._spawn = spawn
        self._mixer = mixer
        self._impact_bursts: Mapping[ImpactKind, EffectBurstSettings] = {
            ImpactKind.TARGET: settings.target_hit,
            ImpactKind.OBSTACLE: settings.obstacle_hit,
        }

    def on_impact(self, impact: ProjectileImpact) -> None:
        self._play_burst(self._impact_bursts[impact.kind], impact.position)

    def on_destroyed(self, destroyed: Destroyed) -> None:
        self._play_burst(self._settings.tank_destroyed, destroyed.position)

    def on_obstacle_destroyed(self, destroyed: Destroyed) -> None:
        self._play_burst(self._settings.obstacle_destroyed, destroyed.position)

    def on_bonus_collected(self, collected: BonusCollected) -> None:
        self._play_burst(self._settings.bonus_collected, collected.position)

    def _play_burst(self, burst: EffectBurstSettings, position: Vector2) -> None:
        for effect_id in burst.effects:
            self._spawn(self._factory.create(effect_id, position))
        self._mixer.play(burst.sound)
