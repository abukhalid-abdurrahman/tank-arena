"""Engine and track sounds whose loudness follows how hard the object is moving."""

from typing import Optional

from components.audio_component import AudioComponent
from components.component import Component
from components.rigid_body_component import RigidBodyComponent
from math_utils import move_towards
from settings import EngineSoundSettings


class EngineSoundComponent(Component):
    """Drives two loops on the owner's AudioComponent from its rigid body's motion.

    * engine loop: ``idle_volume`` when standing still, up to ``max_volume``
      at full speed or full turning rate,
    * tracks loop: silent when still, up to ``tracks_max_volume``.

    pygame cannot change a sound's pitch at runtime, so "the engine works
    harder" is expressed through volume. The volume moves toward its
    target at ``volume_change_rate`` per second, so starting and stopping
    swell and fade instead of jumping.

    Loop lifetime (pause on deactivate, stop on destroy) belongs to the
    AudioComponent, so this class only decides *how loud*.
    """

    def __init__(
        self,
        settings: EngineSoundSettings,
        full_speed: float,
        full_angular_velocity: float,
    ) -> None:
        super().__init__()
        self._settings = settings
        self._full_speed = full_speed
        self._full_angular_velocity = full_angular_velocity
        self._effort = 0.0
        self._started = False

    @property
    def effort(self) -> float:
        """Smoothed 0..1 measure of how hard the engine works."""
        return self._effort

    def update(self, delta_time: float) -> None:
        audio = self._audio()
        if audio is None:
            return
        if not self._started:
            audio.start_loop(self._settings.engine_sound, self._settings.idle_volume)
            audio.start_loop(self._settings.tracks_sound, 0.0)
            self._started = True

        self._effort = move_towards(self._effort, self._target_effort(), self._settings.volume_change_rate * delta_time)
        settings = self._settings
        audio.set_loop_volume(
            settings.engine_sound, settings.idle_volume + (settings.max_volume - settings.idle_volume) * self._effort
        )
        audio.set_loop_volume(settings.tracks_sound, settings.tracks_max_volume * self._effort)

    def _target_effort(self) -> float:
        body = self.game_object.get_component(RigidBodyComponent)
        driving = body.speed / self._full_speed
        turning = abs(body.angular_velocity) / self._full_angular_velocity
        return min(max(driving, turning), 1.0)

    def _audio(self) -> Optional[AudioComponent]:
        if self.game_object.has_component(AudioComponent):
            return self.game_object.get_component(AudioComponent)
        return None
