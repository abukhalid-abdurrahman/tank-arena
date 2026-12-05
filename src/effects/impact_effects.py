"""Turns projectile impacts into explosions, sparks, smoke and sound."""

from typing import Callable, Mapping

from combat.impact import ImpactKind, ProjectileImpact
from components.audio_component import AudioComponent
from effects.effect_factory import EffectFactory
from game_objects.game_object import GameObject
from settings import CombatEffectsSettings, ImpactSettings

SpawnFunction = Callable[[GameObject], None]


class ImpactEffects:
    """Listener for ``ProjectileImpact`` events (Observer pattern).

    Projectiles report *that* they hit something; this class decides what
    it looks and sounds like, from configuration:

    * which effects to spawn, per kind of impact (damaging hit or not),
    * which sound to play.

    Effects appear at the contact point the PhysicsSystem estimated, so a
    shell striking the side of a tank explodes on the side, not at the
    tank's center. Nothing here depends on what was hit.

    Sounds go through an AudioComponent owned by the scene (an "arena
    speaker"), so no extra audio system is introduced.
    """

    def __init__(
        self,
        factory: EffectFactory,
        settings: CombatEffectsSettings,
        spawn: SpawnFunction,
        audio: AudioComponent,
    ) -> None:
        self._factory = factory
        self._spawn = spawn
        self._audio = audio
        self._by_kind: Mapping[ImpactKind, ImpactSettings] = {
            ImpactKind.TARGET: settings.target_hit,
            ImpactKind.OBSTACLE: settings.obstacle_hit,
        }

    def __call__(self, impact: ProjectileImpact) -> None:
        impact_settings = self._by_kind[impact.kind]
        for effect_id in impact_settings.effects:
            self._spawn(self._factory.create(effect_id, impact.position))
        self._audio.play(impact_settings.sound)
