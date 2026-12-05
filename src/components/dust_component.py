"""Dust puffs kicked up behind the tracks of a moving object."""

import random
from typing import Optional, Sequence

import pygame
from pygame.math import Vector2

from components.component import Component
from components.rigid_body_component import RigidBodyComponent
from effects.animation import AnimationClip, draw_frame
from effects.particle_pool import ParticlePool
from settings import DustSettings

# Sides of the hull dust is emitted from: left track, right track.
TRACK_SIDES = (-1, 1)


class DustComponent(Component):
    """Emits pooled dust particles at the rear of both tracks; more dust at higher speed.

    Emission rate scales with speed: ``emission_rate * speed / full_speed``.
    Fractional particles carry over between frames, so 12.5 particles per
    second really averages 12.5 at any frame rate. Particles live in world
    space, so dust stays where it was kicked up while the tank drives on.

    Each particle plays the smoke clip over its lifetime (small puff ->
    big cloud -> dissipating): the clip's frame duration is the lifetime
    divided by the frame count, and the particle's age picks the frame.
    The pool decides how long a particle lives; the shared AnimationClip
    decides which frame that age shows, exactly as for every other effect.
    No per-particle scaling or alpha work happens at render time.

    ``rng`` is injectable so tests get deterministic dust.
    """

    def __init__(
        self,
        frames: Sequence[pygame.Surface],
        settings: DustSettings,
        full_speed: float,
        rng: Optional[random.Random] = None,
    ) -> None:
        super().__init__()
        self._clip = AnimationClip(frames=tuple(frames), frame_duration=settings.lifetime / len(frames))
        self._settings = settings
        self._full_speed = full_speed
        self._rng = rng or random.Random()
        self._pool = ParticlePool(settings.max_particles)
        self._pending_emission = 0.0
        self._track_offsets = tuple(
            Vector2(side * settings.track_offset.x, settings.track_offset.y) for side in TRACK_SIDES
        )

    @property
    def particles(self) -> ParticlePool:
        return self._pool

    def update(self, delta_time: float) -> None:
        self._pool.update(delta_time)
        speed = self.game_object.get_component(RigidBodyComponent).speed
        if speed < self._settings.min_speed:
            self._pending_emission = 0.0
            return

        speed_ratio = min(speed / self._full_speed, 1.0)
        self._pending_emission += self._settings.emission_rate * speed_ratio * delta_time
        while self._pending_emission >= 1.0:
            self._pending_emission -= 1.0
            self._emit_one()

    def render(self, surface: pygame.Surface) -> None:
        for particle in self._pool.alive_particles():
            draw_frame(surface, self._clip.frame_at(particle.age), particle.position, 0.0, self._clip)

    def on_destroy(self) -> None:
        self._pool.clear()

    def _emit_one(self) -> None:
        transform = self.game_object.transform
        # Alternate tracks at random so both sides get roughly equal dust.
        offset = self._rng.choice(self._track_offsets)
        position = transform.position + offset.rotate(transform.rotation)
        drift = Vector2(self._settings.drift_speed, 0).rotate(self._rng.uniform(0.0, 360.0))
        self._pool.emit(position, drift, self._settings.lifetime)
