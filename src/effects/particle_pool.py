"""A fixed-size pool of simple particles (Object Pool pattern)."""

from dataclasses import dataclass, field
from typing import Iterator, List

from pygame.math import Vector2


@dataclass
class Particle:
    """One short-lived point that drifts and ages. Reused, never reallocated."""

    position: Vector2 = field(default_factory=Vector2)
    velocity: Vector2 = field(default_factory=Vector2)
    age: float = 0.0
    lifetime: float = 1.0
    alive: bool = False

    @property
    def life_fraction(self) -> float:
        """0.0 when spawned, approaching 1.0 at the end of its life."""
        return min(self.age / self.lifetime, 1.0)


class ParticlePool:
    """Pre-allocates every particle once and recycles dead ones.

    Dust spawns dozens of particles per second per tank. Creating and
    garbage-collecting an object for each would make allocation churn in
    the hottest loop of the game. A fixed pool also caps the cost of a
    busy scene: when it is full, the oldest particle is reused.

    The pool is effect-agnostic (no images, no pygame drawing), so smoke,
    sparks or debris can reuse it.
    """

    def __init__(self, capacity: int) -> None:
        self._particles: List[Particle] = [Particle() for _ in range(capacity)]
        self._next_index = 0

    def emit(self, position: Vector2, velocity: Vector2, lifetime: float) -> Particle:
        particle = self._claim()
        # Update the existing vectors in place instead of creating new ones.
        particle.position.update(position)
        particle.velocity.update(velocity)
        particle.age = 0.0
        particle.lifetime = lifetime
        particle.alive = True
        return particle

    def update(self, dt: float) -> None:
        for particle in self._particles:
            if not particle.alive:
                continue
            particle.age += dt
            if particle.age >= particle.lifetime:
                particle.alive = False
                continue
            particle.position += particle.velocity * dt

    def alive_particles(self) -> Iterator[Particle]:
        return (particle for particle in self._particles if particle.alive)

    @property
    def alive_count(self) -> int:
        return sum(particle.alive for particle in self._particles)

    @property
    def capacity(self) -> int:
        return len(self._particles)

    def clear(self) -> None:
        for particle in self._particles:
            particle.alive = False

    def _claim(self) -> Particle:
        # Ring-buffer order: after a full lap the slot we land on holds the
        # oldest particle, so "full pool" naturally recycles the oldest one.
        for _ in range(len(self._particles)):
            particle = self._particles[self._next_index]
            self._next_index = (self._next_index + 1) % len(self._particles)
            if not particle.alive:
                return particle
        oldest = self._particles[self._next_index]
        self._next_index = (self._next_index + 1) % len(self._particles)
        return oldest
